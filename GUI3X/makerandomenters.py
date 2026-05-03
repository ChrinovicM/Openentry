import argparse
import random
import sqlite3
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import filedialog, messagebox

from formattable2 import formattable, formattable_query


DEFAULT_DB = "doorentry.db"
DEFAULT_ROOMS = [
	(17, 1028), (17, 102), (17, 1000), (17, 101),
	(25, 333), (25, 100), (25, 101), (25, 206), (25, 400),
	(42, 100), (42, 101), (42, 210),
]
DEFAULT_PEOPLE = [1007, 99, 84, 66]
OLD_SCHEMA = {
	"permissions": {
		"building": "buildingid",
		"room": "roomid",
		"person": "userid",
		"start": "starttime",
		"end": "endtime",
	},
	"log": {
		"person": "userid",
		"building": "buildingid",
		"room": "roomid",
		"enter": "enterTime",
	},
}
NEW_SCHEMA = {
	"permissions": {
		"building": "building_id",
		"room": "room_id",
		"person": "person_id",
		"start": "start_time",
		"end": "end_time",
	},
	"log": {
		"person": "person_id",
		"building": "building_id",
		"room": "room_id",
		"enter": "enter_time",
	},
}


def get_columns(conn, tablename):
	cursor = conn.execute(f"pragma table_info({tablename})")
	return [row[1] for row in cursor.fetchall()]


def check_database(conn):
	for schema in (OLD_SCHEMA, NEW_SCHEMA):
		if schema_matches(conn, schema):
			return schema
	raise ValueError(
		"Database must have permissions and log tables using either the GUI3X "
		"column names or the project Setup.sql column names."
	)


def schema_matches(conn, schema):
	for tablename, mapping in schema.items():
		existing = set(get_columns(conn, tablename))
		required = set(mapping.values())
		if not required.issubset(existing):
			return False
	return True


def parse_schedule_time(schedule_value):
	day_text, time_text = schedule_value.split(",", 1)
	hour_text, minute_text = time_text.split(":", 1)
	return int(day_text), int(hour_text), int(minute_text)


def time_as_minutes(hour, minute):
	return hour * 60 + minute


def day_matches(permission_day, swipe_day):
	return permission_day == -1 or permission_day == swipe_day


def time_matches(swipe_time, start_time, end_time):
	_, swipe_hour, swipe_minute = parse_schedule_time(f"-1,{swipe_time}")
	_, start_hour, start_minute = parse_schedule_time(start_time)
	_, end_hour, end_minute = parse_schedule_time(end_time)

	swipe = time_as_minutes(swipe_hour, swipe_minute)
	start = time_as_minutes(start_hour, start_minute)
	end = time_as_minutes(end_hour, end_minute)

	if start <= end:
		return start <= swipe <= end
	return swipe >= start or swipe <= end


def permission_row_allows(row, schema, swipe_day, swipe_time):
	start_column = schema["permissions"]["start"]
	end_column = schema["permissions"]["end"]
	start_day, _, _ = parse_schedule_time(row[start_column])
	end_day, _, _ = parse_schedule_time(row[end_column])
	return (
		day_matches(start_day, swipe_day)
		and day_matches(end_day, swipe_day)
		and time_matches(swipe_time, row[start_column], row[end_column])
	)


def can_enter(conn, buildingid, roomid, userid, swipe_day, swipe_time, schema=None):
	schema = schema or check_database(conn)
	permissions = schema["permissions"]
	query = f"""
		select
			{permissions["building"]},
			{permissions["room"]},
			{permissions["person"]},
			{permissions["start"]},
			{permissions["end"]}
		from permissions
		where {permissions["building"]} = ?
		  and {permissions["person"]} = ?
		  and ({permissions["room"]} = ? or {permissions["room"]} = -1)
	"""
	cursor = conn.execute(query, (buildingid, userid, roomid))
	rows = cursor.fetchall()
	for row in rows:
		permission = {
			permissions["building"]: row[0],
			permissions["room"]: row[1],
			permissions["person"]: row[2],
			permissions["start"]: row[3],
			permissions["end"]: row[4],
		}
		if permission_row_allows(permission, schema, swipe_day, swipe_time):
			return True
	return False


def random_time():
	hour = random.randint(0, 23)
	minute = random.randint(0, 59)
	return f"{hour:02d}:{minute:02d}"


def random_date(start_year=2022, end_year=2027):
	start = datetime(start_year, 1, 1)
	end = datetime(end_year, 12, 31)
	days = (end - start).days
	return start + timedelta(days=random.randint(0, days))


def get_people(conn, schema):
	person_column = schema["permissions"]["person"]
	cursor = conn.execute(f"select distinct {person_column} from permissions order by {person_column}")
	people = [row[0] for row in cursor.fetchall()]
	return people or DEFAULT_PEOPLE


def get_room_locations(conn, schema):
	building_column = schema["permissions"]["building"]
	room_column = schema["permissions"]["room"]
	cursor = conn.execute(f"""
		select distinct {building_column}, {room_column}
		from permissions
		where {room_column} <> -1
		order by {building_column}, {room_column}
	""")
	rooms = [(row[0], row[1]) for row in cursor.fetchall()]
	return rooms or DEFAULT_ROOMS


def insert_log(conn, userid, buildingid, roomid, enter_time, schema):
	log = schema["log"]
	query = (
		f"insert into log ({log['person']}, {log['building']}, {log['room']}, {log['enter']}) "
		"values (?, ?, ?, ?)"
	)
	conn.execute(query, (userid, buildingid, roomid, enter_time))


def generate_random_entries(count, dbname=DEFAULT_DB, seed=None, show_denied=True):
	if count < 1:
		raise ValueError("Count must be at least 1.")
	if seed not in (None, ""):
		random.seed(int(seed))

	attempts = []
	with sqlite3.connect(dbname) as conn:
		schema = check_database(conn)
		people = get_people(conn, schema)
		rooms = get_room_locations(conn, schema)
		granted_count = 0

		for _ in range(count):
			buildingid, roomid = random.choice(rooms)
			userid = random.choice(people)
			date_value = random_date()
			swipe_day = date_value.weekday()
			swipe_time = random_time()
			enter_time = f"{date_value:%Y-%m-%d} {swipe_time}"
			granted = can_enter(conn, buildingid, roomid, userid, swipe_day, swipe_time, schema)

			if granted:
				insert_log(conn, userid, buildingid, roomid, enter_time, schema)
				granted_count += 1

			if granted or show_denied:
				attempts.append((
					"GRANTED" if granted else "DENIED",
					userid,
					buildingid,
					roomid,
					swipe_day,
					swipe_time,
					enter_time,
				))

	return attempts, granted_count


def format_attempts(attempts, granted_count):
	header = ["result", "userid", "buildingid", "roomid", "dow", "time", "enterTime"]
	summary = f"{granted_count} records were inserted into the log table.\n\n"
	return summary + formattable(attempts, header)


def run_cli(args):
	attempts, granted_count = generate_random_entries(args.count, args.db, args.seed, args.show_denied)
	print(format_attempts(attempts, granted_count))
	if args.show_log:
		print(recent_log(args.db))


def recent_log(dbname):
	with sqlite3.connect(dbname) as conn:
		schema = check_database(conn)
		enter_column = schema["log"]["enter"]
	return formattable_query(f"select * from log order by {enter_column} desc limit 50", dbname)


class RandomEntryApp:
	def __init__(self, root):
		self.root = root
		self.root.title("CSC 310 Random Door Swipe Generator")
		self.dbname = tk.StringVar(value=DEFAULT_DB)
		self.count = tk.StringVar(value="25")
		self.seed = tk.StringVar(value="")
		self.show_denied = tk.BooleanVar(value=True)
		self.status = tk.StringVar(value="Ready")
		self.build_widgets()

	def build_widgets(self):
		top = tk.Frame(self.root, padx=10, pady=10)
		top.pack(fill=tk.X)

		tk.Label(top, text="Database").grid(row=0, column=0, sticky=tk.W)
		tk.Entry(top, textvariable=self.dbname, width=45).grid(row=0, column=1, padx=6)
		tk.Button(top, text="Browse", command=self.browse_db).grid(row=0, column=2)

		tk.Label(top, text="Attempts").grid(row=1, column=0, sticky=tk.W, pady=6)
		tk.Entry(top, textvariable=self.count, width=10).grid(row=1, column=1, sticky=tk.W, padx=6)

		tk.Label(top, text="Seed").grid(row=2, column=0, sticky=tk.W)
		tk.Entry(top, textvariable=self.seed, width=10).grid(row=2, column=1, sticky=tk.W, padx=6)
		tk.Checkbutton(top, text="Show denied attempts", variable=self.show_denied).grid(row=2, column=1, sticky=tk.E)

		buttons = tk.Frame(self.root, padx=10, pady=6)
		buttons.pack(fill=tk.X)
		tk.Button(buttons, text="Generate Entries", command=self.generate).pack(side=tk.LEFT)
		tk.Button(buttons, text="Show Recent Log", command=self.show_log).pack(side=tk.LEFT, padx=6)
		tk.Button(buttons, text="Clear Output", command=self.clear_output).pack(side=tk.LEFT)
		tk.Label(buttons, textvariable=self.status).pack(side=tk.RIGHT)

		output_frame = tk.Frame(self.root, padx=10, pady=10)
		output_frame.pack(fill=tk.BOTH, expand=True)

		tk.Label(output_frame, text="Transcript Output").pack(anchor=tk.W)
		self.output = tk.Text(output_frame, height=24, width=110, font=("Courier New", 10))
		scrollbar = tk.Scrollbar(output_frame, command=self.output.yview)
		self.output.configure(yscrollcommand=scrollbar.set)
		self.output.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
		scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

	def browse_db(self):
		filename = filedialog.askopenfilename(
			title="Choose SQLite database",
			filetypes=[("SQLite database", "*.db *.sqlite *.sqlite3"), ("All files", "*.*")]
		)
		if filename:
			self.dbname.set(filename)

	def generate(self):
		try:
			count = int(self.count.get())
			attempts, granted_count = generate_random_entries(
				count,
				self.dbname.get(),
				self.seed.get(),
				self.show_denied.get(),
			)
			self.set_output(format_attempts(attempts, granted_count))
			self.status.set("Entries generated")
		except Exception as exc:
			self.status.set("Generation failed")
			messagebox.showerror("Generation error", str(exc))

	def show_log(self):
		try:
			output = recent_log(self.dbname.get())
			self.set_output(output)
			self.status.set("Recent log loaded")
		except Exception as exc:
			self.status.set("Log query failed")
			messagebox.showerror("Database error", str(exc))

	def clear_output(self):
		self.output.delete("1.0", tk.END)
		self.status.set("Output cleared")

	def set_output(self, output):
		self.output.delete("1.0", tk.END)
		self.output.insert("1.0", output)


def run_gui():
	root = tk.Tk()
	RandomEntryApp(root)
	root.mainloop()


def build_parser():
	parser = argparse.ArgumentParser(description="Generate random door-entry attempts.")
	parser.add_argument("--cli", action="store_true", help="Run in command-line mode instead of Tkinter.")
	parser.add_argument("--db", default=DEFAULT_DB, help="SQLite database file.")
	parser.add_argument("--count", type=int, default=25, help="Number of random attempts to generate.")
	parser.add_argument("--seed", default=None, help="Optional random seed for repeatable output.")
	parser.add_argument("--show-denied", action="store_true", help="Include denied attempts in CLI output.")
	parser.add_argument("--show-log", action="store_true", help="Show the 50 most recent log records after generation.")
	return parser


if __name__ == "__main__":
	arguments = build_parser().parse_args()
	if arguments.cli:
		run_cli(arguments)
	else:
		run_gui()
