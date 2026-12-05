import sqlite3,re
from pathlib import Path
DB=Path(__file__).with_name('index.db')
def connect():
 c=sqlite3.connect(DB); c.execute('CREATE VIRTUAL TABLE IF NOT EXISTS pages USING fts5(url UNINDEXED,title,body)'); return c
def add(c,url,title,body):
 c.execute('DELETE FROM pages WHERE url=?',(url,)); c.execute('INSERT INTO pages VALUES(?,?,?)',(url,title,body)); c.commit()
def search(q):
 terms=re.findall(r'\w+',q[:300])[:20]
 if not terms:return []
 with connect() as c:
  return [dict(url=u,title=t,description=s) for u,t,s in c.execute("SELECT url,title,snippet(pages,2,'','',' … ',32) FROM pages WHERE pages MATCH ? ORDER BY bm25(pages,0,5,1) LIMIT 30",(' OR '.join('"'+x+'"' for x in terms),))]
