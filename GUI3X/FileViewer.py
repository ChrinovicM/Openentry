import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


DBNAME = "doorentry.db"
TABLES = ["buildings", "people", "rooms", "permissions", "exceptions", "log"]


def connect(dbname=DBNAME):
	return sqlite3.connect(dbname)


def table_names(dbname=DBNAME):
	with connect(dbname) as conn:
		rows = conn.execute(
			"select name from sqlite_master where type='table' order by name"
		).fetchall()
	return [row[0] for row in rows]


def query_rows(query, params=None, dbname=DBNAME):
	with connect(dbname) as conn:
		cursor = conn.execute(query, params or [])
		rows = cursor.fetchall()
		columns = [description[0] for description in cursor.description]
	return columns, rows


def required_tables_status(dbname=DBNAME):
	existing = set(table_names(dbname))
	missing = sorted(set(TABLES) - existing)
	return missing


class FileViewer:
	"""
	Simple CSC 310 database viewer.

	The old file was a generic text-file viewer. For this project, this file now
	views the door entry database tables and runs the required analytics queries.
	"""

	def __init__(self, dbname=DBNAME):
		self.dbname = dbname
		self.root = tk.Tk()
		self.root.title("CSC 310 Door Entry Database Viewer")
		self.root.geometry("1040x680")
		self.selected_table = tk.StringVar(value="people")
		self.person_id = tk.StringVar(value="1007")
		self.building_id = tk.StringVar(value="17")
		self.room_id = tk.StringVar(value="1028")
		self.status = tk.StringVar(value="Ready")
		self.build_widgets()
		self.check_database()
		self.refresh_table()

	def build_widgets(self):
		top = ttk.Frame(self.root, padding=10)
		top.pack(fill=tk.X)
		ttk.Label(top, text="Database").pack(side=tk.LEFT)
		self.db_entry = ttk.Entry(top, width=55)
		self.db_entry.insert(0, self.dbname)
		self.db_entry.pack(side=tk.LEFT, padx=6)
		ttk.Button(top, text="Browse", command=self.browse_db).pack(side=tk.LEFT)
		ttk.Button(top, text="Check Tables", command=self.check_database).pack(side=tk.LEFT, padx=6)

		self.tabs = ttk.Notebook(self.root)
		self.tabs.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

		self.tables_tab = ttk.Frame(self.tabs, padding=10)
		self.analytics_tab = ttk.Frame(self.tabs, padding=10)
		self.transcript_tab = ttk.Frame(self.tabs, padding=10)
		self.tabs.add(self.tables_tab, text="Browse Tables")
		self.tabs.add(self.analytics_tab, text="Analytics")
		self.tabs.add(self.transcript_tab, text="Transcript")

		self.build_tables_tab()
		self.build_analytics_tab()
		self.build_transcript_tab()

		ttk.Label(self.root, textvariable=self.status).pack(anchor=tk.W, padx=12, pady=(0, 8))

	def build_tables_tab(self):
		controls = ttk.Frame(self.tables_tab)
		controls.pack(fill=tk.X)
		ttk.Label(controls, text="Table").pack(side=tk.LEFT)
		self.table_combo = ttk.Combobox(
			controls,
			textvariable=self.selected_table,
			values=TABLES,
			state="readonly",
			width=22,
		)
		self.table_combo.pack(side=tk.LEFT, padx=6)
		ttk.Button(controls, text="View Table", command=self.refresh_table).pack(side=tk.LEFT)
		ttk.Button(controls, text="Refresh Tables", command=self.refresh_table_list).pack(side=tk.LEFT, padx=6)

		self.table_tree = self.make_tree(self.tables_tab)

	def build_analytics_tab(self):
		controls = ttk.LabelFrame(self.analytics_tab, text="Parameters", padding=10)
		controls.pack(fill=tk.X)
		self.add_labeled_entry(controls, "Person ID", self.person_id, 0, 0)
		self.add_labeled_entry(controls, "Building ID", self.building_id, 0, 1)
		self.add_labeled_entry(controls, "Room ID", self.room_id, 0, 2)

		buttons = ttk.Frame(self.analytics_tab)
		buttons.pack(fill=tk.X, pady=8)
		ttk.Button(buttons, text="Run All 10 Analytics Queries", command=self.run_all_analytics).pack(side=tk.LEFT)
		ttk.Button(buttons, text="Entries Per Room", command=lambda: self.show_query(1)).pack(side=tk.LEFT, padx=6)
		ttk.Button(buttons, text="Entries Per Person", command=lambda: self.show_query(2)).pack(side=tk.LEFT)

		self.analytics_text = tk.Text(self.analytics_tab, height=12, font=("Consolas", 10))
		self.analytics_text.pack(fill=tk.BOTH, expand=True)

	def build_transcript_tab(self):
		controls = ttk.Frame(self.transcript_tab)
		controls.pack(fill=tk.X)
		ttk.Button(controls, text="Generate Transcript", command=self.generate_transcript).pack(side=tk.LEFT)
		ttk.Button(controls, text="Save Transcript As...", command=self.save_transcript).pack(side=tk.LEFT, padx=6)
		self.transcript_text = tk.Text(self.transcript_tab, height=20, font=("Consolas", 10))
		self.transcript_text.pack(fill=tk.BOTH, expand=True, pady=(8, 0))

	def add_labeled_entry(self, parent, label, variable, row, column):
		ttk.Label(parent, text=label).grid(row=row, column=column, sticky=tk.W)
		ttk.Entry(parent, textvariable=variable, width=14).grid(row=row + 1, column=column, sticky=tk.W, padx=(0, 10))

	def make_tree(self, parent):
		frame = ttk.Frame(parent)
		frame.pack(fill=tk.BOTH, expand=True, pady=(8, 0))
		tree = ttk.Treeview(frame, show="headings")
		yscroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=tree.yview)
		xscroll = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, command=tree.xview)
		tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
		tree.grid(row=0, column=0, sticky=tk.NSEW)
		yscroll.grid(row=0, column=1, sticky=tk.NS)
		xscroll.grid(row=1, column=0, sticky=tk.EW)
		frame.rowconfigure(0, weight=1)
		frame.columnconfigure(0, weight=1)
		return tree

	def set_tree(self, tree, columns, rows):
		tree.delete(*tree.get_children())
		tree["columns"] = columns
		for column in columns:
			tree.heading(column, text=column)
			tree.column(column, width=max(110, len(column) * 12), anchor=tk.W)
		for row in rows:
			tree.insert("", tk.END, values=row)

	def current_db(self):
		self.dbname = self.db_entry.get().strip() or DBNAME
		return self.dbname

	def browse_db(self):
		filename = filedialog.askopenfilename(
			title="Choose SQLite database",
			filetypes=[("SQLite database", "*.db *.sqlite *.sqlite3"), ("All files", "*.*")],
		)
		if filename:
			self.db_entry.delete(0, tk.END)
			self.db_entry.insert(0, filename)
			self.check_database()
			self.refresh_table()

	def check_database(self):
		try:
			missing = required_tables_status(self.current_db())
			if missing:
				self.status.set("Missing required tables: " + ", ".join(missing))
				messagebox.showwarning("Database Check", "Missing required tables: " + ", ".join(missing))
			else:
				self.status.set("Database has all required CSC 310 tables.")
		except Exception as exc:
			self.status.set("Database check failed.")
			messagebox.showerror("Database Error", str(exc))

	def refresh_table_list(self):
		try:
			names = [name for name in table_names(self.current_db()) if name != "sqlite_sequence"]
			self.table_combo["values"] = names
			if self.selected_table.get() not in names and names:
				self.selected_table.set(names[0])
			self.refresh_table()
		except Exception as exc:
			messagebox.showerror("Table Error", str(exc))

	def refresh_table(self):
		try:
			table = self.selected_table.get()
			if not table.replace("_", "").isalnum():
				raise ValueError("Invalid table name.")
			columns, rows = query_rows(f"select * from {table}", dbname=self.current_db())
			self.set_tree(self.table_tree, columns, rows)
			self.status.set(f"Showing {len(rows)} rows from {table}.")
		except Exception as exc:
			self.status.set("Could not load table.")
			messagebox.showerror("Table Error", str(exc))

	def analytics_query(self, number):
		person_id = int(self.person_id.get())
		building_id = int(self.building_id.get())
		room_id = int(self.room_id.get())
		queries = {
			1: (
				"How many times was each room entered?",
				"""
				select l.building_id, b.name as building_name, l.room_id, r.purpose, count(*) as entry_count
				from log l
				left join buildings b on b.building_id = l.building_id
				left join rooms r on r.building_id = l.building_id and r.room_id = l.room_id
				group by l.building_id, b.name, l.room_id, r.purpose
				order by l.building_id, l.room_id
				""",
				(),
			),
			2: (
				"How many times did each person enter any room?",
				"""
				select l.person_id, p.name, p.role, count(*) as entry_count
				from log l
				left join people p on p.person_id = l.person_id
				group by l.person_id, p.name, p.role
				order by l.person_id
				""",
				(),
			),
			3: (
				"How many times did person P enter room R?",
				"""
				select person_id, building_id, room_id, count(*) as entry_count
				from log
				where person_id = ? and building_id = ? and room_id = ?
				""",
				(person_id, building_id, room_id),
			),
			4: (
				"Sorted date/times for person P entering room R.",
				"""
				select enter_time
				from log
				where person_id = ? and building_id = ? and room_id = ?
				order by enter_time
				""",
				(person_id, building_id, room_id),
			),
			5: (
				"Who has permission to enter a building and room?",
				"""
				select p.person_id, pe.name, pe.role, p.authority_level, p.start_time, p.end_time
				from permissions p
				join people pe on pe.person_id = p.person_id
				where p.building_id = ? and (p.room_id = ? or p.room_id = -1)
				order by p.person_id, p.room_id, p.start_time
				""",
				(building_id, room_id),
			),
			6: (
				"Who has the highest authority level?",
				"""
				select person_id, name, role, authority_level
				from people
				where authority_level = (select max(authority_level) from people)
				order by person_id
				""",
				(),
			),
			7: (
				"Show building status, name, and location ordered by status.",
				"""
				select building_id, name, location, status
				from buildings
				order by status desc, name
				""",
				(),
			),
			8: (
				"Which rooms can person P enter by authority level?",
				"""
				select r.building_id, b.name as building_name, r.room_id, r.purpose
				from rooms r
				join buildings b on b.building_id = r.building_id
				join people pe on pe.person_id = ?
				where b.status = 1
				  and pe.authority_level >= coalesce((
					select min(authority_level)
					from permissions p
					where p.building_id = r.building_id and (p.room_id = r.room_id or p.room_id = -1)
				  ), 1)
				order by r.building_id, r.room_id
				""",
				(person_id,),
			),
			9: (
				"Roles of people with permission for building/room.",
				"""
				select distinct pe.role
				from permissions p
				join people pe on pe.person_id = p.person_id
				where p.building_id = ? and (p.room_id = ? or p.room_id = -1)
				order by pe.role
				""",
				(building_id, room_id),
			),
			10: (
				"Who has permission for building/room in a time frame?",
				"""
				select pe.person_id, pe.name, pe.role, p.building_id, p.room_id, p.authority_level, p.start_time, p.end_time
				from permissions p
				join people pe on pe.person_id = p.person_id
				where p.building_id = ? and (p.room_id = ? or p.room_id = -1)
				order by pe.person_id, p.room_id, p.start_time
				""",
				(building_id, room_id),
			),
		}
		return queries[number]

	def show_query(self, number):
		try:
			title, query, params = self.analytics_query(number)
			columns, rows = query_rows(query, params, self.current_db())
			self.analytics_text.delete("1.0", tk.END)
			self.analytics_text.insert(tk.END, title + "\n")
			self.analytics_text.insert(tk.END, self.format_rows(columns, rows))
			self.status.set(f"Analytics query {number} returned {len(rows)} rows.")
		except Exception as exc:
			messagebox.showerror("Analytics Error", str(exc))

	def run_all_analytics(self):
		try:
			parts = []
			for number in range(1, 11):
				title, query, params = self.analytics_query(number)
				columns, rows = query_rows(query, params, self.current_db())
				parts.append(f"{number}. {title}")
				parts.append(self.format_rows(columns, rows))
			self.analytics_text.delete("1.0", tk.END)
			self.analytics_text.insert(tk.END, "\n".join(parts))
			self.status.set("Ran all 10 analytics queries.")
		except Exception as exc:
			messagebox.showerror("Analytics Error", str(exc))

	def generate_transcript(self):
		try:
			parts = ["CSC 310 Door Entry System Transcript", ""]
			for table in TABLES:
				columns, rows = query_rows(f"select * from {table}", dbname=self.current_db())
				parts.append(f"Table: {table}")
				parts.append(self.format_rows(columns, rows))
			for number in range(1, 11):
				title, query, params = self.analytics_query(number)
				columns, rows = query_rows(query, params, self.current_db())
				parts.append(f"{number}. {title}")
				parts.append(self.format_rows(columns, rows))
			text = "\n".join(parts)
			self.transcript_text.delete("1.0", tk.END)
			self.transcript_text.insert(tk.END, text)
			self.status.set("Transcript generated.")
		except Exception as exc:
			messagebox.showerror("Transcript Error", str(exc))

	def save_transcript(self):
		if not self.transcript_text.get("1.0", tk.END).strip():
			self.generate_transcript()
		filename = filedialog.asksaveasfilename(
			title="Save transcript",
			defaultextension=".txt",
			filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
		)
		if not filename:
			return
		with open(filename, "w", encoding="utf-8") as file:
			file.write(self.transcript_text.get("1.0", tk.END))
		self.status.set(f"Transcript saved to {filename}.")

	def format_rows(self, columns, rows):
		widths = [len(column) for column in columns]
		for row in rows:
			for index, value in enumerate(row):
				widths[index] = max(widths[index], len(str(value)))
		line = "+" + "+".join("-" * (width + 2) for width in widths) + "+"
		output = [line]
		output.append("| " + " | ".join(str(column).ljust(widths[index]) for index, column in enumerate(columns)) + " |")
		output.append(line)
		for row in rows:
			output.append("| " + " | ".join(str(value).ljust(widths[index]) for index, value in enumerate(row)) + " |")
		output.append(line)
		return "\n".join(output) + "\n"

	def mainloop(self):
		self.root.mainloop()


def main():
	viewer = FileViewer()
	viewer.mainloop()


if __name__ == "__main__":
	main()
