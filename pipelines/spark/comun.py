"""Funciones comunes. Los datos de Silver y Gold se escriben solo en Parquet."""

from pathlib import Path
import json
from pyspark.sql import SparkSession, functions as F, types as T

ROOT = Path("/workspace")


# %% 1. Iniciar Spark y configurar la lectura y escritura
def session():
    """Crea la sesion Spark con tipos estrictos y compresion Parquet Snappy."""
    s = (
        SparkSession.builder.appName("IngresosMunicipalesMedallion")
        .config("spark.sql.shuffle.partitions", "8")
        .config("spark.default.parallelism", "2")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.ansi.enabled", "true")
        .config("spark.sql.debug.maxToStringFields", "20")
        .config("spark.sql.parquet.compression.codec", "snappy")
        .config("spark.sql.adaptive.enabled", "true")
        .getOrCreate()
    )
    s.sparkContext.setLogLevel("WARN")
    return s


# %% 2. Herramientas comunes de una ejecucion
class Context:
    def __init__(self, spark, run, read_only=False):
        self.spark = spark
        self.run = run
        self.stage = ROOT / "medallion/ejecuciones" / run
        self.silver = self.stage / "silver"
        self.gold = self.stage / "gold"
        self.read_only = read_only
        state = self.stage / "estado.json"
        published = (
            state.exists()
            and json.loads(state.read_text()).get("estado") == "PUBLICADO_LOCAL"
        )
        if published:
            if not read_only:
                raise ValueError(
                    "La corrida ya fue publicada. Usar un identificador nuevo; las corridas publicadas no se reanudan."
                )
            self.silver = ROOT / "medallion/silver"
            self.gold = ROOT / "medallion/gold"
        self.catalog = json.loads((self.stage / "catalogo_esquemas.json").read_text())
        self.config = json.loads((ROOT / "pipelines/spark/config.json").read_text())
        self.checks = []
        # Distribuir módulos propios a los workers, incluso en local[2].
        for module in [
            "pipelines/spark/comun.py",
            "pipelines/spark/plata.py",
            "pipelines/spark/conceptos.py",
        ]:
            spark.sparkContext.addPyFile(str(ROOT / module))

    def check(self, name, ok, detail="", warning=False):
        # Una regla reejecutada sustituye su resultado anterior; no oculta
        # fallas de reglas que no se han vuelto a comprobar.
        self.checks = [r for r in self.checks if r["regla"] != name]
        self.checks.append(
            {
                "regla": name,
                "resultado": "CUMPLE" if ok else "OBSERVACION" if warning else "FALLA",
                "detalle": str(detail),
            }
        )
        self.save_checks()
        if not ok and not warning:
            raise ValueError(name + ": " + str(detail))

    def save_checks(self):
        dest = self.stage / "calidad"
        dest.mkdir(exist_ok=True)
        (dest / "ControlesSpark.json").write_text(
            json.dumps(self.checks, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def read(self, rel):
        """Lee CSV con nombres registrados y tipos STRING; Silver convierte los tipos."""
        info = self.catalog[rel]
        # Esquema explícito del aterrizaje: todas las columnas fuente como texto.
        # Las conversiones tipadas se hacen en Spark SQL y se validan después.
        schema = T.StructType(
            [T.StructField(n, T.StringType(), True) for n in info["columnas"]]
        )
        df = (
            self.spark.read.schema(schema)
            .option("header", True)
            .option("sep", info["separador"])
            .option("encoding", info["encoding"])
            .option("mode", "FAILFAST")
            .option("enforceSchema", False)
            .option("multiLine", not rel.startswith("SIAF/"))
            .option("quote", '"')
            .option("escape", '"')
            .csv(str(ROOT / info["bronze"]))
        )
        return df.withColumn("_source_file", F.input_file_name()).withColumn(
            "_ingest_ts", F.current_timestamp()
        )

    def write(self, df, name, layer="silver", partition=None):
        """Guarda una tabla Parquet; permite particiones y bloquea contextos de consulta."""
        if self.read_only:
            raise ValueError("Contexto de inspección: no puede escribir datos.")
        path = (self.silver if layer == "silver" else self.gold) / name
        writer = df.write.mode("overwrite")
        if partition:
            writer = writer.partitionBy(partition)
        writer.parquet(str(path))
        print(f"[{layer.upper()}] {name}", flush=True)

    def load(self, name, layer="silver"):
        return self.spark.read.parquet(
            str((self.silver if layer == "silver" else self.gold) / name)
        )

    def unique(self, df, cols, label):
        """Comprueba que cada combinacion de columnas clave sea unica."""
        n = df.count()
        distinct = df.select(*cols).distinct().count()
        self.check("PK_" + label, n == distinct, f"{n} filas / {distinct} claves")

    def fk(self, fact, dim, label):
        """Cuenta claves sin municipio usando left_anti y bloquea si hay huerfanos."""
        n = fact.join(F.broadcast(dim.select("ubigeo")), "ubigeo", "left_anti").count()
        self.check("FK_" + label, n == 0, f"{n} huérfanos")
