import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk


DBNAME = "doorentry.db"

SAMPLE_PEOPLE = [
	(2001, "Evan Engineer", "student", 2, "engineering"),
	(2002, "Fiona Faculty", "faculty", 4, "science"),
	(2003, "Sam Security", "staff", 3, "security"),
	(2004, "Nia Network Admin", "admin", 5, "information technology"),
	(2005, "Maya Maintenance", "staff", 2, "facilities"),
]


def connect():
	return sqlite3.connect(DBNAME)


def required_tables_exist():
	required = {"buildings", "people", "rooms", "permissions", "log", "exceptions"}
	with connect() as conn:
		rows = conn.execute("select name from sqlite_master where type='table'").fetchall()
	existing = {row[0] for row in rows}
	return required.issubset(existing), sorted(required - existing)


def add_person(person_id, name, role, authority_level, person_group):
	with connect() as conn:
		conn.execute(
			"""
			insert or replace into people
				(person_id, name, role, authority_level, person_group)
			values (?, ?, ?, ?, ?)
			""",
			(person_id, name, role, authority_level, person_group),
		)


def delete_person(person_id):
	with connect() as conn:
		used_in_permissions = conn.execute(
			"select count(*) from permissions where person_id = ?",
			(person_id,),
		).fetchone()[0]
		used_in_log = conn.execute(
			"select count(*) from log where person_id = ?",
			(person_id,),
		).fetchone()[0]
		if used_in_permissions or used_in_log:
			raise ValueError("This person is used in permissions or log records and should not be deleted.")
		conn.execute("delete from people where person_id = ?", (person_id,))


class PeopleManagerApp:
	def __init__(self, root):
		self.root = root
		self.root.title("CSC 310 People Manager")
		self.person_id = tk.StringVar(value="2001")
		self.name = tk.StringVar(value="Evan Engineer")
		self.role = tk.StringVar(value="student")
		self.authority_level = tk.StringVar(value="2")
		self.person_group = tk.StringVar(value="engineering")
		self.status = tk.StringVar(value="Ready")
		self.build_widgets()
		self.check_tables()
		self.refresh_people()

	def build_widgets(self):
		container = ttk.Frame(self.root, padding=12)
		container.pack(fill=tk.BOTH, expand=True)

		title = ttk.Label(container, text="People / Character Manager", font=("Segoe UI", 15, "bold"))
		title.pack(anchor=tk.W)
		ttk.Label(container, text="Add people to the people table in doorentry.db.").pack(anchor=tk.W, pady=(0, 10))

		form = ttk.LabelFrame(container, text="Person Details", padding=12)
		form.pack(fill=tk.X)
		for column in range(5):
			form.columnconfigure(column, weight=1)

		self.add_entry(form, "Person ID", self.person_id, 0, 0)
		self.add_entry(form, "Name", self.name, 0, 1)
		self.add_combo(form, "Role", self.role, ["student", "faculty", "staff", "admin"], 0, 2)
		self.add_entry(form, "Authority Level", self.authority_level, 0, 3)
		self.add_entry(form, "Group", self.person_group, 0, 4)

		buttons = ttk.Frame(container)
		buttons.pack(fill=tk.X, pady=10)
		ttk.Button(buttons, text="Add / Update Person", command=self.save_person).pack(side=tk.LEFT)
		ttk.Button(buttons, text="Add Sample People", command=self.add_sample_people).pack(side=tk.LEFT, padx=8)
		ttk.Button(buttons, text="Delete Selected Person", command=self.delete_selected_person).pack(side=tk.LEFT)
		ttk.Button(buttons, text="Refresh", command=self.refresh_people).pack(side=tk.LEFT, padx=8)

		table_frame = ttk.Frame(container)
		table_frame.pack(fill=tk.BOTH, expand=True)
		self.people_tree = ttk.Treeview(table_frame, show="headings")
		self.people_tree["columns"] = ("person_id", "name", "role", "authority_level", "person_group")
		for column in self.people_tree["columns"]:
			self.people_tree.heading(column, text=column)
			self.people_tree.column(column, width=150, anchor=tk.W)
		self.people_tree.column("person_id", width=90)
		self.people_tree.column("authority_level", width=120)

		scroll_y = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.people_tree.yview)
		scroll_x = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.people_tree.xview)
		self.people_tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
		self.people_tree.grid(row=0, column=0, sticky=tk.NSEW)
		scroll_y.grid(row=0, column=1, sticky=tk.NS)
		scroll_x.grid(row=1, column=0, sticky=tk.EW)
		table_frame.rowconfigure(0, weight=1)
		table_frame.columnconfigure(0, weight=1)
		self.people_tree.bind("<<TreeviewSelect>>", self.load_selected_person)

		ttk.Label(container, textvariable=self.status).pack(anchor=tk.W, pady=(8, 0))

	def add_entry(self, parent, label, variable, row, column):
		ttk.Label(parent, text=label).grid(row=row, column=column, sticky=tk.W, pady=(0, 4))
		entry = ttk.Entry(parent, textvariable=variable, width=22)
		entry.grid(row=row + 1, column=column, sticky=tk.EW, padx=(0, 8))

	def add_combo(self, parent, label, variable, values, row, column):
		ttk.Label(parent, text=label).grid(row=row, column=column, sticky=tk.W, pady=(0, 4))
		combo = ttk.Combobox(parent, textvariable=variable, values=values, width=20)
		combo.grid(row=row + 1, column=column, sticky=tk.EW, padx=(0, 8))

	def check_tables(self):
		ok, missing = required_tables_exist()
		if ok:
			self.status.set("All required tables exist in doorentry.db.")
		else:
			self.status.set("Missing tables: " + ", ".join(missing))
			messagebox.showerror("Database problem", "Missing tables: " + ", ".join(missing))

	def save_person(self):
		try:
			person_id = int(self.person_id.get())
			name = self.name.get().strip()
			role = self.role.get().strip()
			authority_level = int(self.authority_level.get())
			person_group = self.person_group.get().strip()

			if not name or not role:
				raise ValueError("Name and role are required.")
			if authority_level < 1 or authority_level > 5:
				raise ValueError("Authority level must be between 1 and 5.")

			add_person(person_id, name, role, authority_level, person_group)
			self.status.set(f"Saved person {person_id}.")
			self.refresh_people()
		except Exception as exc:
			messagebox.showerror("Could not save person", str(exc))
			self.status.set("Save failed.")

	def add_sample_people(self):
		try:
			for person in SAMPLE_PEOPLE:
				add_person(*person)
			self.status.set("Sample people added to the people table.")
			self.refresh_people()
		except Exception as exc:
			messagebox.showerror("Could not add sample people", str(exc))
			self.status.set("Sample insert failed.")

	def delete_selected_person(self):
		selected = self.people_tree.selection()
		if not selected:
			messagebox.showwarning("No selection", "Select a person first.")
			return
		person_id = int(self.people_tree.item(selected[0], "values")[0])
		if not messagebox.askyesno("Delete person", f"Delete person {person_id}?"):
			return
		try:
			delete_person(person_id)
			self.status.set(f"Deleted person {person_id}.")
			self.refresh_people()
		except Exception as exc:
			messagebox.showerror("Could not delete person", str(exc))
			self.status.set("Delete failed.")

	def load_selected_person(self, _event=None):
		selected = self.people_tree.selection()
		if not selected:
			return
		values = self.people_tree.item(selected[0], "values")
		self.person_id.set(values[0])
		self.name.set(values[1])
		self.role.set(values[2])
		self.authority_level.set(values[3])
		self.person_group.set(values[4])

	def refresh_people(self):
		self.people_tree.delete(*self.people_tree.get_children())
		with connect() as conn:
			rows = conn.execute(
				"""
				select person_id, name, role, authority_level, person_group
				from people
				order by person_id
				"""
			).fetchall()
		for row in rows:
			self.people_tree.insert("", tk.END, values=row)


def main():
	root = tk.Tk()
	PeopleManagerApp(root)
	root.geometry("900x520")
	root.mainloop()


if __name__ == "__main__":
	main()
