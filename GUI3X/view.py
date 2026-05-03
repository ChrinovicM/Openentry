import sqlite3
from formattable2 import *
	
conn = sqlite3.connect("doorentry.db")
cursor = conn.cursor()
cursor.execute("select * from log")
rows = cursor.fetchall()
#print(rows)
print(formattable(rows, "person_id, building_id, room_id, enter_time"))
