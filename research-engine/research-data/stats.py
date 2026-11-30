import sqlite3, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
db = sqlite3.connect(pathlib.Path(__file__).with_name("research.db")); db.row_factory = sqlite3.Row
q = lambda s: db.execute(s).fetchall()
print("tools", q("select count(*) n from tool")[0]["n"])
print("sources", q("select count(*) n from source")[0]["n"], dict((r[0], r[1]) for r in q("select source_type,count(*) from source group by 1")))
print("claims by state", dict((r[0], r[1]) for r in q("select state,count(*) from claim group by 1")))
print("tool verification", dict((r[0], r[1]) for r in q("select verification_status,count(*) from tool group by 1")))
print("evidence excerpts", q("select count(*) n from evidence")[0]["n"])
from aih.db import connect
from aih import claims
for r in q("select tool_id,name,primary_category,verification_status from tool"):
    c = claims.research_confidence(db, r["tool_id"]); n = q(f"select count(*) n from claim where tool_id='{r['tool_id']}'")[0]["n"]
    print(r["tool_id"], r["name"], r["primary_category"], r["verification_status"], "claims", n, "conf", c["label"], "complete", c["completeness"], "missing", ",".join(c["missing_required_fields"]))
