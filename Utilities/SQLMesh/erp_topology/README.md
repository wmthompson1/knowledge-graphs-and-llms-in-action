# ERP structural metadata in SQLMesh

This separate SQLMesh project registers the checked-in ERP tables as external
models and materializes table, column, and foreign-key-column metadata from an
**empty, disposable SQL Server fixture**. It does not read business rows or
connect to a live ERP database. It neither integrates with the ontology mosaic
nor creates graph IDs. SQLMesh lineage covers the three views and their catalog
snapshot; it does not automatically connect them to the external models or to
Ontop mappings.

The topology project uses the shared `Utilities/SQLMesh/db.db`, with its
SQLMesh state isolated in the `sqlmesh_erp_topology` schema so its plans do not
replace the main project's SQLMesh environments. Its development views must
be materialized in that database before the alignment reader can use it.
Applying a topology plan writes metadata to this shared, tracked database;
do not replace or delete it when rebuilding the fixture.

The generated [external declarations](external_models.yaml) cover all DDL
tables, including tables without Ontop mappings. Regenerate and check them from
the repository root after changing ERP DDL:

```sh
python Utilities/SQLMesh/erp_topology/generate_external_models.py
python Utilities/SQLMesh/erp_topology/generate_external_models.py --check
```

SQLMesh/SQLGlot normalizes the two SQL Server `ntext` columns to
`VARCHAR(MAX)` in external declarations. The metadata snapshot retains the
SQL Server catalog's actual `ntext` type; do not treat the normalized
declaration as proof of equivalent storage or Unicode semantics.

## Disposable fixture

Install the [root requirements](../../../requirements.txt) into an existing
Python environment. The Microsoft driver also needs its platform runtime
libraries, including `libltdl` on Linux. SQL Server 2022 and Docker are needed.
The following commands accept the SQL Server container license, create only
synthetic empty tables, and bind the published port to loopback. Run from the
repository root. Choose a unique container name if `erp-topology-sql` already
exists; do not reuse or remove a shared container.

```sh
WORK="$(mktemp -d)"
chmod 700 "$WORK"
export WORK
python - <<'PY'
import os, pathlib, secrets
p = pathlib.Path(os.environ["WORK"])
admin = "Mx!" + secrets.token_hex(20) + "aA9"
reader = "Rp!" + secrets.token_hex(20) + "aA9"
(p / "sql.env").write_text("MSSQL_SA_PASSWORD=" + admin + "\n")
(p / "reader.password").write_text(reader)
(p / "reader.sql").write_text(
    "CREATE LOGIN erp_topology_reader WITH PASSWORD = '" + reader + "';\n"
    "GO\nUSE erp_topology_fixture;\nGO\n"
    "CREATE USER erp_topology_reader FOR LOGIN erp_topology_reader;\n"
    "GRANT VIEW DEFINITION TO erp_topology_reader;\n"
    "DENY SELECT ON SCHEMA::dbo TO erp_topology_reader;\n"
    "DENY SELECT ON SCHEMA::Staging TO erp_topology_reader;\nGO\n"
)
for name in ("sql.env", "reader.password", "reader.sql"):
    (p / name).chmod(0o600)
PY
openssl req -x509 -newkey rsa:2048 -nodes -days 1 \
  -keyout "$WORK/server.key" -out "$WORK/server.crt" -subj '/CN=localhost' \
  -addext 'subjectAltName=DNS:localhost' \
  -addext 'extendedKeyUsage=serverAuth' \
  -addext 'keyUsage=digitalSignature,keyEncipherment'
printf '[network]\ntlscert = /etc/ssl/erp-topology.crt\ntlskey = /etc/ssl/erp-topology.key\ntlsprotocols = 1.2\nforceencryption = 1\n' > "$WORK/mssql.conf"
chmod 644 "$WORK/server.key" "$WORK/server.crt" "$WORK/mssql.conf"
python ontology/erp/ontop-ontology-poc/mrp_time_phased/generate_fixture.py --schema-only > "$WORK/schema.sql"
docker run -d --name erp-topology-sql -p 127.0.0.1::1433 \
  -e ACCEPT_EULA=Y --env-file "$WORK/sql.env" \
  --mount "type=bind,src=$WORK/server.crt,dst=/etc/ssl/erp-topology.crt,readonly" \
  --mount "type=bind,src=$WORK/server.key,dst=/etc/ssl/erp-topology.key,readonly" \
  --mount "type=bind,src=$WORK/mssql.conf,dst=/var/opt/mssql/mssql.conf,readonly" \
  mcr.microsoft.com/mssql/server:2022-latest
```

Wait for SQL Server to start. The `-C` option below is only for local
administrative setup inside the disposable container; the SQLMesh connection
uses certificate validation.

```sh
ready=0
for attempt in $(seq 1 60); do
  if docker exec erp-topology-sql sh -c '"/opt/mssql-tools18/bin/sqlcmd" -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -C -b -Q "SELECT 1"' > "$WORK/ready.log" 2>&1; then
    ready=1
    break
  fi
  sleep 2
done
test "$ready" = 1 || { echo "SQL Server did not become ready; inspect $WORK/ready.log" >&2; exit 1; }
docker exec erp-topology-sql sh -c '"/opt/mssql-tools18/bin/sqlcmd" -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -C -b -Q "CREATE DATABASE erp_topology_fixture"'
docker exec -i erp-topology-sql sh -c '"/opt/mssql-tools18/bin/sqlcmd" -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -C -b -d erp_topology_fixture' < "$WORK/schema.sql"
docker exec -i erp-topology-sql sh -c '"/opt/mssql-tools18/bin/sqlcmd" -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -C -b' < "$WORK/reader.sql"
```

All fixture tables are empty; foreign keys are enabled and checked. The
principal has database-level `VIEW DEFINITION` but is denied `SELECT` on both
fixture schemas. The snapshot also rejects principals with effective table
column `SELECT` permission. Database-wide `DENY SELECT` is not suitable because
it can block access to system metadata.

## Materialize metadata

Use the port shown by `docker port erp-topology-sql 1433`, and keep the
certificate and credentials local. `SSL_CERT_FILE` points to the fixture's
trusted certificate; hostname verification is fixed to `localhost`.

```sh
export ERP_TOPOLOGY_SERVER="127.0.0.1,PORT"
export ERP_TOPOLOGY_DATABASE="erp_topology_fixture"
export ERP_TOPOLOGY_USER="erp_topology_reader"
export ERP_TOPOLOGY_PASSWORD="$(cat "$WORK/reader.password")"
export SSL_CERT_FILE="$WORK/server.crt"
cd Utilities/SQLMesh/erp_topology
sqlmesh info
sqlmesh plan dev --auto-apply --no-prompts
```

The `erp_topology.tables`, `erp_topology.columns`, and
`erp_topology.foreign_keys` views use catalog/schema/table/column names as
natural components. A composite foreign key has one row per ordered column
pair, grouped by the source table and constraint name. Connections and
permissions fail closed. There is no automatic refresh; rerun explicitly after
reprovisioning. Only use the fixture and certificate created for this purpose.

Afterward, stop and remove only the container created above, unset the password,
and delete the specific temporary files and directory you created:

```sh
docker rm -f erp-topology-sql
unset ERP_TOPOLOGY_PASSWORD
rm "$WORK/sql.env" "$WORK/reader.password" "$WORK/reader.sql" "$WORK/server.key" "$WORK/server.crt" "$WORK/mssql.conf" "$WORK/schema.sql" "$WORK/ready.log"
rmdir "$WORK"
```

The shared Ontop mapping covers only tables for which the ontology generator
found a primary key; the snapshot's foreign-key metadata includes relationships
from unmapped tables too. Neither this project nor synthetic Ontop testing
proves real ERP schema parity, complete RDF behavior, or user-intent resolution.

## Ontology alignment

After materializing the `dev` models, inspect the metadata-only crosswalk:

```sh
python solder_alignment.py --metadata-db /absolute/path/to/Utilities/SQLMesh/db.db
```

The JSON output has `summary`, `requirement_evidence`, and `diagnostics`
sections. It compares all mapping sources against the SQL Server catalog
snapshot and loaded SQLMesh external types, verifies catalog foreign keys
against the checked-in fixture DDL, and relates REQUIREMENT properties to the
shared ontology. Unsupported or ambiguous input fails rather than producing
partial evidence for mapping blocks, source SQL and the REQUIREMENT target.
Other OBDA targets are not fully validated. No ERP source SQL is executed. See the
[local knowledge loop](../../../kb/ontology_pipeline/README.md) for persistent
module-scoped query identifiers and the stdio librarian MCP.
