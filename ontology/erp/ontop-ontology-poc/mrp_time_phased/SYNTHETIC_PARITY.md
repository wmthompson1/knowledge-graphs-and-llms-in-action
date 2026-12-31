# Synthetic SQL Server and Ontop parity

This manual procedure uses **only synthetic data** and the complete shared
[`erp-obda.obda`](../../schema/erp-obda.obda) and
[`erp-schema.ttl`](../../schema/erp-schema.ttl). It does not connect to ERP or
validate the calculated MRP graph. Run from the repository root in a Bash shell.

The fixture generator reads every SQL file in [`../../ddl`](../../ddl) and
checks every mapped source column against it. It creates all tables and primary
keys, removes empty `DEFAULT` clauses from the supplied DDL, inserts a synthetic
row for each mapped table (two for `REQUIREMENT`), and adds foreign keys with
`NOCHECK` after seeding. Foreign-key values are not a consistent business
dataset, and existing rows are not constraint-validated. This is a catalog and
mapping fixture, not a reconstruction of ERP data or behavior. The generated
SQL refuses to run outside a database named `erp_mrp_fixture`; use it only in
the new disposable container below.

## Prerequisites and isolation

- Docker with a working daemon, Python 3, curl, sufficient local resources,
  and permission to use the following images. SQL Server requires acceptance
  of [Microsoft's license terms](https://go.microsoft.com/fwlink/?linkid=857698).
- SQL Server 2022 and Ontop 5.3.0 with Microsoft JDBC 12.8.1 for Java 11.
  The example uses SQL Server's 2022-latest tag; record its resolved digest
  when reporting a run. Ontop's existing SQLite POC is not a substitute.
- These commands create containers named `mrp-parity-sql` and
  `mrp-parity-ontop` and network `mrp-parity-net`. Check that none already
  exist; do not reuse, stop, or remove another user's resources. Use a private
  working directory outside the repository. Docker administrators can inspect
  container configuration, so this procedure is for synthetic credentials only.

Stop on any command failure. Create private synthetic credentials and download
the public JDBC driver (the working directory is retained for cleanup):

```bash
umask 077
export WORK="$(mktemp -d)"
mkdir "$WORK/jdbc"
curl --fail --location --silent --show-error \
  -o "$WORK/jdbc/mssql-jdbc.jar" \
  https://repo.maven.apache.org/maven2/com/microsoft/sqlserver/mssql-jdbc/12.8.1.jre11/mssql-jdbc-12.8.1.jre11.jar
python3 - <<'PY'
import os
import secrets
from pathlib import Path

work = Path(os.environ["WORK"])
admin = "Mx!" + secrets.token_hex(20) + "aA9"
reader = "Mx!" + secrets.token_hex(20) + "aA9"
(work / "sql.env").write_text("MSSQL_SA_PASSWORD=" + admin + "\n")
(work / "reader.env").write_text("SQLCMDPASSWORD=" + reader + "\n")
(work / "reader.sql").write_text(
    "CREATE LOGIN [mrp_fixture_reader] WITH PASSWORD = '" + reader + "';\n"
    "USE [erp_mrp_fixture];\n"
    "CREATE USER [mrp_fixture_reader] FOR LOGIN [mrp_fixture_reader];\n"
    "GRANT SELECT ON SCHEMA::[dbo] TO [mrp_fixture_reader];\n"
    "GRANT VIEW DEFINITION TO [mrp_fixture_reader];\n"
)
(work / "ontop.properties").write_text(
    "jdbc.url=jdbc:sqlserver://mrp-parity-sql:1433;"
    "databaseName=erp_mrp_fixture;encrypt=true;trustServerCertificate=true\n"
    "jdbc.driver=com.microsoft.sqlserver.jdbc.SQLServerDriver\n"
    "jdbc.user=mrp_fixture_reader\njdbc.password=" + reader + "\n"
)
PY
```

`trustServerCertificate=true` is only for this isolated synthetic container;
use verified TLS and organization-approved credentials for real systems.

## Build the fixture

```bash
docker network create --internal mrp-parity-net
docker run -d --name mrp-parity-sql --network mrp-parity-net \
  -e ACCEPT_EULA=Y --env-file "$WORK/sql.env" mcr.microsoft.com/mssql/server:2022-latest

ready=0
for attempt in $(seq 1 36); do
  if docker exec mrp-parity-sql /bin/bash -c \
    'export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"; /opt/mssql-tools18/bin/sqlcmd -C -S localhost -U sa -b -Q "SELECT 1"' \
    >/dev/null 2>&1; then ready=1; break; fi
  sleep 5
done
test "$ready" = 1
docker exec mrp-parity-sql /bin/bash -c \
  'export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"; /opt/mssql-tools18/bin/sqlcmd -C -S localhost -U sa -b -Q "CREATE DATABASE [erp_mrp_fixture]"'
python3 -B ontology/erp/ontop-ontology-poc/mrp_time_phased/generate_fixture.py > "$WORK/fixture.sql"
docker exec -i mrp-parity-sql /bin/bash -c \
  'export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"; /opt/mssql-tools18/bin/sqlcmd -C -S localhost -U sa -d erp_mrp_fixture -b' \
  < "$WORK/fixture.sql" > "$WORK/load.log" 2>&1
docker exec -i mrp-parity-sql /bin/bash -c \
  'export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"; /opt/mssql-tools18/bin/sqlcmd -C -S localhost -U sa -b' \
  < "$WORK/reader.sql"
```

The generator loads the fixture in a transaction. If it fails, inspect the
synthetic-only `load.log`; do not proceed with a partial schema. The reader
principal can select `dbo` and inspect database metadata, but cannot modify
the fixture. Leave the database unchanged for both parity reads.

Verify every mapped table/column and its SQL base type against the actual
catalog, using the read-only principal:

```bash
docker exec --env-file "$WORK/reader.env" mrp-parity-sql \
  /opt/mssql-tools18/bin/sqlcmd -C -S localhost -U mrp_fixture_reader \
  -d erp_mrp_fixture -b -W -h -1 -Q \
  "SET NOCOUNT ON; SELECT t.name + '|' + c.name + '|' + ty.name FROM sys.tables t JOIN sys.schemas s ON s.schema_id=t.schema_id JOIN sys.columns c ON c.object_id=t.object_id JOIN sys.types ty ON c.user_type_id=ty.user_type_id WHERE s.name='dbo';" \
  > "$WORK/catalog.txt"
python3 -B ontology/erp/ontop-ontology-poc/mrp_time_phased/probe_catalog.py "$WORK/catalog.txt"
```

## Validate and query Ontop

Mount the actual complete mapping, ontology, private properties, and JDBC
driver. The container runs with the invoking user's UID so it can read the
private files. No port is published outside the internal Docker network.

```bash
docker run --rm --name mrp-parity-validate --network mrp-parity-net \
  --user "$(id -u):$(id -g)" -e ONTOP_JAVA_ARGS=-Xmx2g \
  --mount "type=bind,src=$PWD/ontology/erp/schema,dst=/schema,readonly" \
  --mount "type=bind,src=$WORK/ontop.properties,dst=/run/ontop.properties,readonly" \
  --mount "type=bind,src=$WORK/jdbc,dst=/opt/ontop/jdbc,readonly" \
  --entrypoint /opt/ontop/ontop ontop/ontop:5.3.0 \
  validate -m /schema/erp-obda.obda -t /schema/erp-schema.ttl -p /run/ontop.properties
docker run -d --name mrp-parity-ontop --network mrp-parity-net \
  --user "$(id -u):$(id -g)" -e ONTOP_JAVA_ARGS=-Xmx2g \
  --mount "type=bind,src=$PWD/ontology/erp/schema,dst=/schema,readonly" \
  --mount "type=bind,src=$WORK/ontop.properties,dst=/run/ontop.properties,readonly" \
  --mount "type=bind,src=$WORK/jdbc,dst=/opt/ontop/jdbc,readonly" \
  ontop/ontop:5.3.0 -m /schema/erp-obda.obda -t /schema/erp-schema.ttl -p /run/ontop.properties

ready=0
for attempt in $(seq 1 60); do
  if docker exec mrp-parity-ontop /bin/sh -c \
    'wget -qO- --timeout=5 --header="Content-Type: application/sparql-query" --header="Accept: application/sparql-results+json" --post-data="ASK { ?s a <http://example.com/erp#Requirement> }" http://127.0.0.1:8080/sparql' \
    > "$WORK/ready.json" 2>/dev/null; then ready=1; break; fi
  sleep 5
done
test "$ready" = 1
```

Inspect validation output and endpoint logs for errors; a listening port alone
is not proof of mapping correctness. Ontop 5.3.0 reports OWL 2 QL warnings
for some `xsd:boolean` and `xsd:double` range axioms in the shared ontology;
successful validation does not mean those axioms are supported by its reasoner.
The following probe checks one seeded class per mapping, not every property or
business relationship. The Python image is used only on the internal network:

```bash
docker run --rm --name mrp-parity-probe --network mrp-parity-net \
  --user "$(id -u):$(id -g)" \
  --mount "type=bind,src=$PWD/ontology/erp,dst=/workspace/ontology/erp,readonly" \
  --entrypoint python3 mcr.microsoft.com/devcontainers/python:1-3.11 \
  -B /workspace/ontology/erp/ontop-ontology-poc/mrp_time_phased/probe_mapping.py \
  http://mrp-parity-ontop:8080/sparql
```

## Compare the two requirement rows

Make private copies of both queries with the **same synthetic key**, then
capture complete results. The fixed `sqlcmd` output limits below are sufficient
for these two small synthetic rows, not for arbitrary production results.

```bash
python3 - <<'PY'
import os
from pathlib import Path

work = Path(os.environ["WORK"])
pilot = Path("ontology/erp/ontop-ontology-poc/mrp_time_phased")
values = {"CHANGE_TYPE": "W", "CHANGE_BASE": "FIXTURE", "CHANGE_LOT": "1",
          "CHANGE_SPLIT": "0", "CHANGE_SUB": "0"}
for source, target in (("requirements.sql", "requirements.fixture.sql"),
                       ("requirements.rq", "requirements.fixture.rq")):
    text = (pilot / source).read_text(encoding="utf-8")
    for old, new in values.items():
        text = text.replace(old, new)
    (work / target).write_text(text, encoding="utf-8")
PY
{ printf 'SET NOCOUNT ON;\n'; cat "$WORK/requirements.fixture.sql"; } | \
  docker exec -i --env-file "$WORK/reader.env" mrp-parity-sql \
  /opt/mssql-tools18/bin/sqlcmd -C -S localhost -U mrp_fixture_reader \
  -d erp_mrp_fixture -b -h -1 -y 8000 -w 65535 > "$WORK/sql.json"
docker cp "$WORK/requirements.fixture.rq" mrp-parity-ontop:/tmp/requirements.fixture.rq
docker exec mrp-parity-ontop /bin/sh -c \
  'wget -qO- --timeout=120 --header="Content-Type: application/sparql-query" --header="Accept: application/sparql-results+json" --post-file=/tmp/requirements.fixture.rq http://127.0.0.1:8080/sparql' \
  > "$WORK/sparql.json"
python3 -B ontology/erp/ontop-ontology-poc/mrp_time_phased/compare_requirements.py \
  "$WORK/sql.json" "$WORK/sparql.json"
```

The expected result is `Parity confirmed for 2 requirement records.` Empty
results are inconclusive; mismatches and invalid input are failures. This
proves parity only for the selected fields and synthetic key, not every mapped
property, SQL Server collation, real ERP values, or production planning.

## Recorded synthetic run

With SQL Server 16.0.4325.4 (2022 image digest
`sha256:4525e3efac9f3e241cb003bb2ff2a82818b502f37e12049d788b1a9fa7e13b7f`),
Ontop 5.3.0, and Microsoft JDBC 12.8.1 for Java 11, the fixture created
1,109 tables. The catalog check found all 10,480 mapped columns across 723
tables with matching base types; Ontop validation completed with the OWL 2 QL
warnings above. All 723 class probes returned true, and the two selected
requirement rows matched. The reader had `SELECT` but not `INSERT` permission.
These results do not establish parity for the other mapped properties.

## Cleanup

Only remove the resources created above after confirming they belong to this
run:

```bash
docker rm -f mrp-parity-ontop mrp-parity-sql
docker network rm mrp-parity-net
rm -f -- "$WORK/jdbc/mssql-jdbc.jar" "$WORK/sql.env" "$WORK/reader.env" \
  "$WORK/reader.sql" "$WORK/ontop.properties" "$WORK/fixture.sql" "$WORK/load.log" \
  "$WORK/catalog.txt" "$WORK/ready.json" "$WORK/requirements.fixture.sql" \
  "$WORK/requirements.fixture.rq" "$WORK/sql.json" "$WORK/sparql.json"
rmdir "$WORK/jdbc" "$WORK"
```
