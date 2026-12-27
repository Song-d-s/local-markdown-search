"""Read-only Markdown source indexing and offline SQLite FTS5 querying."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys

MAX_BYTES=2*1024*1024
APP_ID=0x4D445331
EXTENSIONS={".md",".markdown",".mdx"}
class SearchError(ValueError):pass

def connect(db: Path, root: Path|None=None):
    existed=db.exists()
    conn=sqlite3.connect(db)
    try:
        app_id=conn.execute("PRAGMA application_id").fetchone()[0]
        if existed and app_id!=APP_ID:
            raise SearchError("existing database is not a local-markdown-search index")
        if not existed:conn.execute(f"PRAGMA application_id={APP_ID}")
        conn.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS documents (path TEXT PRIMARY KEY, sha256 TEXT NOT NULL)")
        conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS notes USING fts5(path UNINDEXED, title, body, tokenize='unicode61 remove_diacritics 2')")
        if root is not None:
            val=conn.execute("SELECT value FROM settings WHERE key='root'").fetchone()
            if val and val[0]!=str(root):raise SearchError("index already belongs to a different directory; use another --db")
            conn.execute("INSERT OR IGNORE INTO settings VALUES ('root',?)",(str(root),))
        conn.commit()
        return conn
    except (sqlite3.Error,SearchError):
        conn.close()
        raise

def title_for(path,body):
    for line in body.splitlines()[:80]:
        match=re.match(r"^\s{0,3}#\s+(.+?)\s*#*\s*$",line)
        if match:return match.group(1)
    return Path(path).stem

def paths(root):
    def raise_walk(exc):raise exc
    for folder,dirs,names in os.walk(root,followlinks=False,onerror=raise_walk):
        dirs[:]=sorted(d for d in dirs if not d.startswith(".") and d not in {"node_modules","__pycache__"} and not (Path(folder)/d).is_symlink())
        for name in sorted(names):
            if name.startswith("."):continue
            file=Path(folder)/name
            if file.suffix.lower() in EXTENSIONS and not file.is_symlink() and file.is_file():yield file

def index(root:Path,db:Path):
    root=root.resolve()
    if not root.is_dir():raise SearchError("source directory not found")
    if db.is_symlink():raise SearchError("index database cannot be a symbolic link")
    # Prevent accidentally creating/overwriting Markdown input.
    if db.suffix.lower() in EXTENSIONS:raise SearchError("database path cannot be a Markdown file")
    stats={"indexed":0,"unchanged":0,"removed":0,"skipped":0}
    conn=connect(db,root)
    seen=set()
    try:
        with conn:
            old=dict(conn.execute("SELECT path,sha256 FROM documents"))
            for f in paths(root):
                rel=f.relative_to(root).as_posix()
                try:
                    with f.open("rb") as stream:raw=stream.read(MAX_BYTES+1)
                    if len(raw)>MAX_BYTES:stats["skipped"]+=1;continue
                    body=raw.decode("utf-8-sig")
                except (UnicodeError,OSError):
                    stats["skipped"]+=1
                    # Preserve last successful state on transient read errors.
                    if rel in old:seen.add(rel)
                    continue
                seen.add(rel)
                digest=hashlib.sha256(raw).hexdigest()
                if old.get(rel)==digest:stats["unchanged"]+=1;continue
                conn.execute("DELETE FROM notes WHERE path=?",(rel,))
                conn.execute("INSERT INTO notes(path,title,body) VALUES(?,?,?)",(rel,title_for(rel,body),body))
                conn.execute("INSERT OR REPLACE INTO documents VALUES(?,?)",(rel,digest))
                stats["indexed"]+=1
            for rel in sorted(old.keys()-seen):
                conn.execute("DELETE FROM notes WHERE path=?",(rel,))
                conn.execute("DELETE FROM documents WHERE path=?",(rel,))
                stats["removed"]+=1
        return stats
    finally:conn.close()

def fts_query(text,phrase=False):
    terms=re.findall(r"[^\W_]+",text,flags=re.UNICODE)
    if not terms:raise SearchError("search must contain at least one word")
    if len(terms)>50:raise SearchError("search is limited to 50 words")
    if phrase:return '"'+ " ".join(terms)+'"'
    return " AND ".join('"'+term+'"' for term in terms)

def search(db:Path,text,limit=10,phrase=False):
    if not db.is_file():raise SearchError("index database not found; run index first")
    if not 1<=limit<=100:raise SearchError("limit must be 1–100")
    conn=sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True)
    try:
        if conn.execute("PRAGMA application_id").fetchone()[0]!=APP_ID:raise SearchError("not a local-markdown-search index")
        rows=conn.execute("SELECT path,title,snippet(notes,2,'[',']',' … ',18) FROM notes WHERE notes MATCH ? ORDER BY bm25(notes,0,3,1),path LIMIT ?",(fts_query(text,phrase),limit))
        return [{"path":p,"title":t,"snippet":s} for p,t,s in rows]
    finally:conn.close()

def main(argv=None):
    p=argparse.ArgumentParser(description="Offline full-text search for Markdown folders.")
    sub=p.add_subparsers(dest="command",required=True)
    i=sub.add_parser("index");i.add_argument("folder",type=Path);i.add_argument("--db",type=Path,default=Path(".mdsearch.sqlite"));i.add_argument("--json",action="store_true")
    s=sub.add_parser("search");s.add_argument("query");s.add_argument("--db",type=Path,default=Path(".mdsearch.sqlite"));s.add_argument("--limit",type=int,default=10);s.add_argument("--phrase",action="store_true");s.add_argument("--json",action="store_true")
    a=p.parse_args(argv)
    try:
        if a.command=="index":
            result=index(a.folder,a.db)
            print(json.dumps(result,indent=2) if a.json else ", ".join(f"{n} {k}" for k,n in result.items()))
        else:
            result=search(a.db,a.query,a.limit,a.phrase)
            if a.json: print(json.dumps(result,indent=2,ensure_ascii=False))
            elif not result: print("No matching notes.")
            else:
                for row in result:print(f"{row['title']} ({row['path']})\n  {row['snippet'].replace(chr(10),' ')}")
        return 0
    except (OSError,sqlite3.Error,SearchError) as exc:
        print(f"local-markdown-search: {exc}",file=sys.stderr);return 2
