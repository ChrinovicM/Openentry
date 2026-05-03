import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox


def normalize_colnames(colnames):
	if colnames is None:
		return None
	if isinstance(colnames, str):
		return [name.strip() for name in colnames.split(",") if name.strip()]
	return [str(name) for name in colnames]


def formattableX(tablename, dbname):
	return formattable_table(tablename, dbname)


def formattable_table(tablename, dbname="doorentry.db"):
	if not tablename.replace("_", "").isalnum():
		raise ValueError("Table name must contain only letters, numbers, and underscores.")
	return formattable_query(f"select * from {tablename}", dbname)


def formattable_query(query, dbname="doorentry.db", parameters=None, colnames=None):
	conn = sqlite3.connect(dbname)
	try:
		cursor = conn.cursor()
		cursor.execute(query, parameters or [])
		rows = cursor.fetchall()
		if colnames is None and cursor.description is not None:
			colnames = [column[0] for column in cursor.description]
		return formattable(rows, colnames)
	finally:
		conn.close()


def formattable(tuplelist, colnames=None):
	colnames = normalize_colnames(colnames)
	rows = [tuple(row) for row in tuplelist]

	if colnames is not None:
		table_rows = [tuple(colnames)] + rows
	elif rows:
		table_rows = rows
	else:
		return "(no rows)\n"

	if not table_rows:
		return "(no rows)\n"

	numcolumns = len(table_rows[0])
	for row in table_rows:
		if len(row) != numcolumns:
			raise ValueError("All rows and column names must have the same number of columns.")

	colwidths = [0] * numcolumns
	for row in table_rows:
		for i in range(0, len(row)):
			colwidths[i] = max(colwidths[i], len(str(row[i])))

	line = make_separator(colwidths)
	rets = line + "\n"
	for rownum, row in enumerate(table_rows):
		rets += "| " + " | ".join(padout(str(row[i]), colwidths[i]) for i in range(numcolumns)) + " |\n"
		if colnames is not None and rownum == 0:
			rets += line + "\n"
	rets += line + "\n"
	return rets


def make_separator(colwidths):
	line = "+"
	for width in colwidths:
		line += "-" * (width + 2)
		line += "+"
	return line


def padout(s, width):
	return s + (" " * (width - len(s)))


class FormatterApp:
	def __init__(self, root):
		self.root = root
		self.root.title("CSC 310 Query Formatter")
		self.dbname = tk.StringVar(value="doorentry.db")
		self.status = tk.StringVar(value="Ready")
		self.build_widgets()

	def build_widgets(self):
		top = tk.Frame(self.root, padx=10, pady=10)
		top.pack(fill=tk.X)

		tk.Label(top, text="Database").pack(side=tk.LEFT)
		tk.Entry(top, textvariable=self.dbname, width=42).pack(side=tk.LEFT, padx=6)
		tk.Button(top, text="Browse", command=self.browse_db).pack(side=tk.LEFT)
		tk.Button(top, text="Show Tables", command=self.show_tables).pack(side=tk.LEFT, padx=6)

		query_frame = tk.Frame(self.root, padx=10)
		query_frame.pack(fill=tk.BOTH, expand=False)

		tk.Label(query_frame, text="SQL Query").pack(anchor=tk.W)
		self.query_text = tk.Text(query_frame, height=5, width=90)
		self.query_text.pack(fill=tk.X)
		self.query_text.insert("1.0", "select * from permissions;")

		buttons = tk.Frame(self.root, padx=10, pady=6)
		buttons.pack(fill=tk.X)
		tk.Button(buttons, text="Run Query", command=self.run_query).pack(side=tk.LEFT)
		tk.Button(buttons, text="Clear Output", command=self.clear_output).pack(side=tk.LEFT, padx=6)
		tk.Label(buttons, textvariable=self.status).pack(side=tk.RIGHT)

		output_frame = tk.Frame(self.root, padx=10, pady=10)
		output_frame.pack(fill=tk.BOTH, expand=True)

		tk.Label(output_frame, text="Formatted Output").pack(anchor=tk.W)
		self.output_text = tk.Text(output_frame, height=22, width=90, font=("Courier New", 10))
		scrollbar = tk.Scrollbar(output_frame, command=self.output_text.yview)
		self.output_text.configure(yscrollcommand=scrollbar.set)
		self.output_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
		scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

	def browse_db(self):
		filename = filedialog.askopenfilename(
			title="Choose SQLite database",
			filetypes=[("SQLite database", "*.db *.sqlite *.sqlite3"), ("All files", "*.*")]
		)
		if filename:
			self.dbname.set(filename)

	def run_query(self):
		query = self.query_text.get("1.0", tk.END).strip()
		if not query:
			messagebox.showwarning("Missing query", "Please enter a SQL query.")
			return
		try:
			output = formattable_query(query, self.dbname.get())
			self.set_output(output)
			self.status.set("Query complete")
		except Exception as exc:
			self.status.set("Query failed")
			messagebox.showerror("Query error", str(exc))

	def show_tables(self):
		query = "select name from sqlite_master where type='table' order by name;"
		try:
			output = formattable_query(query, self.dbname.get())
			self.set_output(output)
			self.status.set("Tables loaded")
		except Exception as exc:
			self.status.set("Could not load tables")
			messagebox.showerror("Database error", str(exc))

	def clear_output(self):
		self.output_text.delete("1.0", tk.END)
		self.status.set("Output cleared")

	def set_output(self, output):
		self.output_text.delete("1.0", tk.END)
		self.output_text.insert("1.0", output)


def main():
	root = tk.Tk()
	FormatterApp(root)
	root.mainloop()


if __name__ == "__main__":
	main()
