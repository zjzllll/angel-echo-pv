from pathlib import Path
import csv,json
rows=list(csv.reader(open('shots.csv',encoding='utf-8-sig')))[1:]
assert rows[0][0]=='0' and rows[-1][1]=='8976' and all(x[1]==y[0] for x,y in zip(rows,rows[1:]))
Path('cuts.js').write_text('var shots='+json.dumps([[int(r[0]),int(r[1]),int(r[5]),r[6],r[12],r[13],int(r[16]),r[18]] for r in rows])+';',encoding='utf8')
