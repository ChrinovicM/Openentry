import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox

from formattable2 import formattable_query


DBNAME = "doorentry.db"


def execute_permission(dbname, action, building_id, room_id, person_id, authority_level, start_time, end_time):
	with sqlite3.connect(dbname) as conn:
		if action == "grant":
			conn.execute(
				"""
				insert or replace into permissions
					(building_id, room_id, person_id, authority_level, start_time, end_time)
				values (?, ?, ?, ?, ?, ?)
				""",
				(building_id, room_id, person_id, authority_level, start_time, end_time),
			)
			return "Permission granted."

		conn.execute(
			"""
			delete from permissions
			where building_id = ?
			  and room_id = ?
			  and person_id = ?
			  and start_time = ?
			""",
			(building_id, room_id, person_id, start_time),
		)
		return "Permission removed."


class AdminPermissionsApp:
	def __init__(self, root):
		self.root = root
		self.root.title("CSC 310 Admin Permissions")
		self.dbname = tk.StringVar(value=DBNAME)
		self.building_id = tk.StringVar(value="17")
		self.room_id = tk.StringVar(value="1028")
		self.person_id = tk.StringVar(value="1007")
		self.authority_level = tk.StringVar(value="5")
		self.start_time = tk.StringVar(value="5,8:00")
		self.end_time = tk.StringVar(value="5,17:00")
		self.status = tk.StringVar(value="Ready")
		self.build_widgets()
		self.refresh_permissions()

	def build_widgets(self):
		container = tk.Frame(self.root, padx=12, pady=12)
		container.pack(fill=tk.BOTH, expand=True)

		self.add_entry(container, "Database", self.dbname, 0, 38)
		tk.Button(container, text="Browse", command=self.browse_db).grid(row=0, column=2, sticky=tk.W, padx=6)
		self.add_entry(container, "Building ID", self.building_id, 1)
		self.add_entry(container, "Room ID (-1 for building)", self.room_id, 2)
		self.add_entry(container, "Person ID", self.person_id, 3)
		self.add_entry(container, "Authority Level", self.authority_level, 4)
		self.add_entry(container, "Start Time", self.start_time, 5)
		self.add_entry(container, "End Time", self.end_time, 6)

		buttons = tk.Frame(container)
		buttons.grid(row=7, column=0, columnspan=3, sticky=tk.W, pady=8)
		tk.Button(buttons, text="Grant Permission", command=self.grant_permission).pack(side=tk.LEFT)
		tk.Button(buttons, text="Remove Permission", command=self.remove_permission).pack(side=tk.LEFT, padx=6)
		tk.Button(buttons, text="Refresh List", command=self.refresh_permissions).pack(side=tk.LEFT)

		self.output = tk.Text(container, width=100, height=22, font=("Courier New", 10))
		scrollbar = tk.Scrollbar(container, command=self.output.yview)
		self.output.configure(yscrollcommand=scrollbar.set)
		self.output.grid(row=8, column=0, columnspan=3, sticky=tk.NSEW)
		scrollbar.grid(row=8, column=3, sticky=tk.NS)
		container.rowconfigure(8, weight=1)
		container.columnconfigure(1, weight=1)

		tk.Label(container, textvariable=self.status).grid(row=9, column=0, columnspan=3, sticky=tk.W, pady=6)

	def add_entry(self, parent, label, variable, row, width=16):
		tk.Label(parent, text=label).grid(row=row, column=0, sticky=tk.W, pady=3)
		tk.Entry(parent, textvariable=variable, width=width).grid(row=row, column=1, sticky=tk.W, padx=6, pady=3)

	def browse_db(self):
		filename = filedialog.askopenfilename(
			title="Choose SQLite database",
			filetypes=[("SQLite database", "*.db *.sqlite *.sqlite3"), ("All files", "*.*")]
		)
		if filename:
			self.dbname.set(filename)
			self.refresh_permissions()

	def grant_permission(self):
		self.save_permission("grant")

	def remove_permission(self):
		self.save_permission("remove")

	def save_permission(self, action):
		try:
			message = execute_permission(
				self.dbname.get(),
				action,
				int(self.building_id.get()),
				int(self.room_id.get()),
				int(self.person_id.get()),
				int(self.authority_level.get()),
				self.start_time.get(),
				self.end_time.get(),
			)
			self.status.set(message)
			self.refresh_permissions()
		except Exception as exc:
			self.status.set("Permission update failed")
			messagebox.showerror("Permission error", str(exc))

	def refresh_permissions(self):
		try:
			output = formattable_query(
				"""
				select
					p.building_id,
					p.room_id,
					p.person_id,
					pe.name,
					p.authority_level,
					p.start_time,
					p.end_time
				from permissions p
				left join people pe on pe.person_id = p.person_id
				order by p.building_id, p.room_id, p.person_id, p.start_time
				""",
				self.dbname.get(),
			)
			self.output.delete("1.0", tk.END)
			self.output.insert("1.0", output)
		except Exception as exc:
			self.status.set("Could not load permissions")
			self.output.delete("1.0", tk.END)
			self.output.insert("1.0", str(exc))


def main():
	root = tk.Tk()
	AdminPermissionsApp(root)
	root.mainloop()


if __name__ == "__main__":
	main()
