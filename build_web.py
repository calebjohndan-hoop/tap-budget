"""Puts the inflow data into index.html (template: web_template.html)."""
import json
from model import *
G = gross_inflow(load())
t = open("web_template.html").read()
open("index.html", "w").write(t.replace("/*DATA*/", "const YEARS=" + json.dumps(YEARS) + ",G=" + json.dumps([[round(float(x), 2) for x in g] for g in G], separators=(",", ":")) + ";"))
