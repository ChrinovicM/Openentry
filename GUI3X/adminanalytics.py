import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox

from formattable2 import formattable


DBNAME = "doorentry.db"


QUERY_TITLES = [
	"1. Entries per room",
	"2. Entries per person",
	"3. Count person P entering room R",
	"4. Times person P entered room R",
	"5. Who has permission for building/room",
	"6. Highest authority level",
	"7. Building status list",
	"8. Rooms person P can enter by authority",
	"9. Roles with permission for building/room",
	"10. Permissions for building/room in time frame",
]


def run_query(dbname, query, params=None):
	with sqlite3.connect(dbname) as conn:
		cursor = conn.execute(query, params or [])
		rows = cursor.fetchall()
		colnames = [column[0] for column in cursor.description]
	return formattable(rows, colnames)


def parse_schedule(schedule_value):
	day_text, time_text = schedule_value.split(",", 1)
	hour_text, minute_text = time_text.split(":", 1)
	return int(day_text), int(hour_text) * 60 + int(minute_text)


def day_overlaps(start_a, end_a, start_b, end_b):
	return start_a == -1 or start_b == -1 or start_a == start_b or end_a == start_b


def time_frame_overlaps(row_start, row_end, search_start, search_end):
	row_start_day, row_start_time = parse_schedule(row_start)
	row_end_day, row_end_time = parse_schedule(row_end)
	search_start_day, search_start_time = parse_schedule(search_start)
	search_end_day, search_end_time = parse_schedule(search_end)

	if not day_overlaps(row_start_day, row_end_day, search_start_day, search_end_day):
		return False
	return row_start_time <= search_end_time and row_end_time >= search_start_time


def query_permissions_in_frame(dbname, building_id, room_id, start_time, end_time):
	query = """
		select
			pe.person_id,
			pe.name,
			pe.role,
			p.building_id,
			p.room_id,
			p.authority_level,
			p.start_time,
			p.end_time
		from permissions p
		join people pe on pe.person_id = p.person_id
		where p.building_id = ?
		  and (p.room_id = ? or p.room_id = -1)
		order by pe.person_id, p.room_id, p.start_time
	"""
	with sqlite3.connect(dbname) as conn:
		rows = conn.execute(query, (building_id, room_id)).fetchall()

	filtered = [
		row for row in rows
		if time_frame_overlaps(row[6], row[7], start_time, end_time)
	]
	return formattable(
		filtered,
		["person_id", "name", "role", "building_id", "room_id", "authority_level", "start_time", "end_time"],
	)


class AdminAnalyticsApp:
	def __init__(self, root):
		self.root = root
		self.root.title("CSC 310 Admin Analytics")
		self.dbname = tk.StringVar(value=DBNAME)
		self.selected_query = tk.StringVar(value=QUERY_TITLES[0])
		self.person_id = tk.StringVar(value="1007")
		self.building_id = tk.StringVar(value="17")
		self.room_id = tk.StringVar(value="1028")
		self.start_time = tk.StringVar(value="5,8:00")
		self.end_time = tk.StringVar(value="5,17:00")
		self.status = tk.StringVar(value="Ready")
		self.build_widgets()

	def build_widgets(self):
		container = tk.Frame(self.root, padx=12, pady=12)
		container.pack(fill=tk.BOTH, expand=True)

		tk.Label(container, text="Database").grid(row=0, column=0, sticky=tk.W)
		tk.Entry(container, textvariable=self.dbname, width=42).grid(row=0, column=1, sticky=tk.W, padx=6)
		tk.Button(container, text="Browse", command=self.browse_db).grid(row=0, column=2, sticky=tk.W)

		tk.Label(container, text="Analytics Query").grid(row=1, column=0, sticky=tk.W, pady=6)
		tk.OptionMenu(container, self.selected_query, *QUERY_TITLES).grid(row=1, column=1, columnspan=2, sticky=tk.W)

		self.add_entry(container, "Person ID", self.person_id, 2)
		self.add_entry(container, "Building ID", self.building_id, 3)
		self.add_entry(container, "Room ID", self.room_id, 4)
		self.add_entry(container, "Start Time", self.start_time, 5)
		self.add_entry(container, "End Time", self.end_time, 6)

		buttons = tk.Frame(container)
		buttons.grid(row=7, column=0, columnspan=3, sticky=tk.W, pady=8)
		tk.Button(buttons, text="Run Selected Query", command=self.run_selected).pack(side=tk.LEFT)
		tk.Button(buttons, text="Run All Transcript", command=self.run_all).pack(side=tk.LEFT, padx=6)
		tk.Button(buttons, text="Clear Output", command=self.clear_output).pack(side=tk.LEFT)

		self.output = tk.Text(container, width=112, height=28, font=("Courier New", 10))
		scrollbar = tk.Scrollbar(container, command=self.output.yview)
		self.output.configure(yscrollcommand=scrollbar.set)
		self.output.grid(row=8, column=0, columnspan=3, sticky=tk.NSEW)
		scrollbar.grid(row=8, column=3, sticky=tk.NS)
		container.rowconfigure(8, weight=1)
		container.columnconfigure(1, weight=1)

		tk.Label(container, textvariable=self.status).grid(row=9, column=0, columnspan=3, sticky=tk.W, pady=6)

	def add_entry(self, parent, label, variable, row):
		tk.Label(parent, text=label).grid(row=row, column=0, sticky=tk.W, pady=3)
		tk.Entry(parent, textvariable=variable, width=16).grid(row=row, column=1, sticky=tk.W, padx=6, pady=3)

	def browse_db(self):
		filename = filedialog.askopenfilename(
			title="Choose SQLite database",
			filetypes=[("SQLite database", "*.db *.sqlite *.sqlite3"), ("All files", "*.*")]
		)
		if filename:
			self.dbname.set(filename)

	def run_selected(self):
		try:
			title = self.selected_query.get()
			output = self.run_by_title(title)
			self.set_output(f"{title}\n{output}")
			self.status.set("Query complete")
		except Exception as exc:
			self.status.set("Query failed")
			messagebox.showerror("Query error", str(exc))

	def run_all(self):
		try:
			parts = []
			for title in QUERY_TITLES:
				parts.append(title)
				parts.append(self.run_by_title(title))
			self.set_output("\n".join(parts))
			self.status.set("Transcript complete")
		except Exception as exc:
			self.status.set("Transcript failed")
			messagebox.showerror("Transcript error", str(exc))

	def run_by_title(self, title):
		dbname = self.dbname.get()
		person_id = int(self.person_id.get())
		building_id = int(self.building_id.get())
		room_id = int(self.room_id.get())

		if title.startswith("1."):
			return run_query(dbname, """
				select
					l.building_id,
					b.name as building_name,
					l.room_id,
					r.purpose,
					count(*) as entry_count
				from log l
				left join buildings b on b.building_id = l.building_id
				left join rooms r on r.building_id = l.building_id and r.room_id = l.room_id
				group by l.building_id, b.name, l.room_id, r.purpose
				order by l.building_id, l.room_id
			""")

		if title.startswith("2."):
			return run_query(dbname, """
				select
					l.person_id,
					p.name,
					p.role,
					count(*) as entry_count
				from log l
				left join people p on p.person_id = l.person_id
				group by l.person_id, p.name, p.role
				order by l.person_id
			""")

		if title.startswith("3."):
			return run_query(dbname, """
				select
					person_id,
					building_id,
					room_id,
					count(*) as entry_count
				from log
				where person_id = ?
				  and building_id = ?
				  and room_id = ?
			""", (person_id, building_id, room_id))

		if title.startswith("4."):
			return run_query(dbname, """
				select enter_time
				from log
				where person_id = ?
				  and building_id = ?
				  and room_id = ?
				order by enter_time
			""", (person_id, building_id, room_id))

		if title.startswith("5."):
			return run_query(dbname, """
				select
					p.person_id,
					pe.name,
					pe.role,
					p.authority_level,
					p.start_time,
					p.end_time
				from permissions p
				join people pe on pe.person_id = p.person_id
				where p.building_id = ?
				  and (p.room_id = ? or p.room_id = -1)
				order by p.person_id, p.room_id, p.start_time
			""", (building_id, room_id))

		if title.startswith("6."):
			return run_query(dbname, """
				select person_id, name, role, authority_level
				from people
				where authority_level = (select max(authority_level) from people)
				order by person_id
			""")

		if title.startswith("7."):
			return run_query(dbname, """
				select building_id, name, location, status
				from buildings
				order by status desc, name
			""")

		if title.startswith("8."):
			return run_query(dbname, """
				with selected_person as (
					select person_id, authority_level
					from people
					where person_id = ?
				),
				candidate_rooms as (
					select distinct
						r.building_id,
						b.name as building_name,
						r.room_id,
						r.purpose,
						p.authority_level as required_authority
					from rooms r
					join buildings b on b.building_id = r.building_id
					join permissions p
					  on p.building_id = r.building_id
					 and (p.room_id = r.room_id or p.room_id = -1)
					join selected_person sp
					  on sp.authority_level >= p.authority_level
					where b.status = 1
				)
				select building_id, building_name, room_id, purpose, min(required_authority) as required_authority
				from candidate_rooms cr
				where not exists (
					select 1
					from permissions existing
					where existing.person_id = ?
					  and existing.building_id = cr.building_id
					  and (existing.room_id = cr.room_id or existing.room_id = -1)
				)
				group by building_id, building_name, room_id, purpose
				order by building_id, room_id
			""", (person_id, person_id))

		if title.startswith("9."):
			return run_query(dbname, """
				select distinct pe.role
				from permissions p
				join people pe on pe.person_id = p.person_id
				where p.building_id = ?
				  and (p.room_id = ? or p.room_id = -1)
				order by pe.role
			""", (building_id, room_id))

		return query_permissions_in_frame(
			dbname,
			building_id,
			room_id,
			self.start_time.get(),
			self.end_time.get(),
		)

	def clear_output(self):
		self.output.delete("1.0", tk.END)
		self.status.set("Output cleared")

	def set_output(self, output):
		self.output.delete("1.0", tk.END)
		self.output.insert("1.0", output)


def main():
	root = tk.Tk()
	AdminAnalyticsApp(root)
	root.mainloop()


if __name__ == "__main__":
	main()
