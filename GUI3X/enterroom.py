import sqlite3
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox


DBNAME = "doorentry.db"
debug = False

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
	"buildings": {
		"building": "building_id",
		"status": "status",
	},
	"exceptions": {
		"building": "building_id",
		"room": "room_id",
		"person": "person_id",
		"start": "start_time",
		"end": "end_time",
	},
}


def get_columns(conn, tablename):
	cursor = conn.execute(
		"select name from sqlite_master where type='table' and name = ?",
		(tablename,),
	)
	if cursor.fetchone() is None:
		return []
	cursor = conn.execute(f"pragma table_info({tablename})")
	return [row[1] for row in cursor.fetchall()]


def schema_matches(conn, schema):
	for tablename in ("permissions", "log"):
		if tablename not in schema:
			continue
		existing = set(get_columns(conn, tablename))
		required = set(schema[tablename].values())
		if not required.issubset(existing):
			return False
	return True


def get_schema(conn):
	for schema in (OLD_SCHEMA, NEW_SCHEMA):
		if schema_matches(conn, schema):
			return schema
	raise ValueError("The database does not contain the required permissions and log columns.")


def table_has_schema(conn, tablename, schema):
	if tablename not in schema:
		return False
	existing = set(get_columns(conn, tablename))
	required = set(schema[tablename].values())
	return required.issubset(existing)


def as_int(value, fieldname):
	try:
		return int(str(value).strip().split()[0])
	except Exception:
		raise ValueError(f"{fieldname} must be a number.")


def parse_dow(dow):
	return as_int(dow, "Day of week")


def parse_time_text(time_text):
	time_text = str(time_text).strip()
	if " " in time_text:
		time_text = time_text.split()[-1]
	if "," in time_text:
		time_text = time_text.split(",", 1)[1]
	pieces = time_text.split(":")
	if len(pieces) < 2:
		raise ValueError("Time must be in HH:MM format.")
	hour = int(pieces[0])
	minute = int(pieces[1])
	if hour < 0 or hour > 23 or minute < 0 or minute > 59:
		raise ValueError("Time must be a valid 24-hour time.")
	return hour, minute


def parse_schedule(schedule_value):
	day_text, time_text = str(schedule_value).strip().split(",", 1)
	hour, minute = parse_time_text(time_text)
	return int(day_text), hour, minute


def minutes(hour, minute):
	return hour * 60 + minute


def day_matches(permission_day, swipe_day):
	return permission_day == -1 or permission_day == swipe_day


def betweenTime(hourminute, starttime, endtime):
	hour, minute = parse_time_text(hourminute)
	_, start_hour, start_minute = parse_schedule(starttime)
	_, end_hour, end_minute = parse_schedule(endtime)

	this_time = minutes(hour, minute)
	start = minutes(start_hour, start_minute)
	end = minutes(end_hour, end_minute)

	if debug:
		print(f"betweenTime: this={this_time} start={start} end={end}")

	if start <= end:
		return start <= this_time <= end
	return this_time >= start or this_time <= end


def schedule_matches(starttime, endtime, dow, theTime):
	start_day, _, _ = parse_schedule(starttime)
	end_day, _, _ = parse_schedule(endtime)
	return (
		day_matches(start_day, dow)
		and day_matches(end_day, dow)
		and betweenTime(theTime, starttime, endtime)
	)


def building_is_open(conn, schema, buildingid):
	if not table_has_schema(conn, "buildings", schema):
		return True

	buildings = schema["buildings"]
	query = f"select {buildings['status']} from buildings where {buildings['building']} = ?"
	cursor = conn.execute(query, (buildingid,))
	row = cursor.fetchone()
	return row is None or int(row[0]) == 1


def has_exception(conn, schema, buildingid, roomid, userid, dow, theTime):
	if not table_has_schema(conn, "exceptions", schema):
		return False

	exceptions = schema["exceptions"]
	query = f"""
		select {exceptions['start']}, {exceptions['end']}
		from exceptions
		where {exceptions['person']} = ?
		  and {exceptions['building']} = ?
		  and ({exceptions['room']} = ? or {exceptions['room']} = -1)
	"""
	cursor = conn.execute(query, (userid, buildingid, roomid))
	for starttime, endtime in cursor.fetchall():
		if schedule_matches(starttime, endtime, dow, theTime):
			return True
	return False


def has_permission(conn, schema, buildingid, roomid, userid, dow, theTime):
	permissions = schema["permissions"]
	query = f"""
		select {permissions['start']}, {permissions['end']}
		from permissions
		where {permissions['building']} = ?
		  and {permissions['person']} = ?
		  and ({permissions['room']} = ? or {permissions['room']} = -1)
	"""
	cursor = conn.execute(query, (buildingid, userid, roomid))
	for starttime, endtime in cursor.fetchall():
		if schedule_matches(starttime, endtime, dow, theTime):
			return True
	return False


def canEnter(buildingid, roomid, userid, dow, theTime):
	try:
		buildingid = as_int(buildingid, "Building id")
		roomid = as_int(roomid, "Room id")
		userid = as_int(userid, "User/person id")
		dow = parse_dow(dow)

		if dow < 0 or dow > 6:
			return False
		parse_time_text(theTime)

		conn = sqlite3.connect(DBNAME)
		try:
			schema = get_schema(conn)
			if not building_is_open(conn, schema, buildingid):
				return False
			if has_exception(conn, schema, buildingid, roomid, userid, dow, theTime):
				return False
			return has_permission(conn, schema, buildingid, roomid, userid, dow, theTime)
		finally:
			conn.close()
	except Exception as exc:
		if debug:
			print(f"canEnter error: {exc}")
		return False


def insert_log(buildingid, roomid, userid, enter_time):
	conn = sqlite3.connect(DBNAME)
	try:
		schema = get_schema(conn)
		log = schema["log"]
		query = (
			f"insert into log ({log['person']}, {log['building']}, {log['room']}, {log['enter']}) "
			"values (?, ?, ?, ?)"
		)
		conn.execute(query, (userid, buildingid, roomid, enter_time))
		conn.commit()
	finally:
		conn.close()


class EnterRoomApp:
	def __init__(self, root):
		self.root = root
		self.root.title("CSC 310 Door Entry")
		self.dbname = tk.StringVar(value=DBNAME)
		self.buildingid = tk.StringVar(value="17")
		self.roomid = tk.StringVar(value="1028")
		self.userid = tk.StringVar(value="1007")
		self.dow = tk.StringVar(value="5")
		self.time = tk.StringVar(value="9:01")
		self.enter_time = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d %H:%M"))
		self.log_granted = tk.BooleanVar(value=True)
		self.status = tk.StringVar(value="Ready")
		self.build_widgets()

	def build_widgets(self):
		container = tk.Frame(self.root, padx=12, pady=12)
		container.pack(fill=tk.BOTH, expand=True)

		self.add_labeled_entry(container, "Database", self.dbname, 0, width=38)
		tk.Button(container, text="Browse", command=self.browse_db).grid(row=0, column=2, padx=6, sticky=tk.W)

		self.add_labeled_entry(container, "Building ID", self.buildingid, 1)
		self.add_labeled_entry(container, "Room ID", self.roomid, 2)
		self.add_labeled_entry(container, "Person/User ID", self.userid, 3)

		tk.Label(container, text="Day of Week").grid(row=4, column=0, sticky=tk.W, pady=4)
		dow_menu = tk.OptionMenu(
			container,
			self.dow,
			"0", "1", "2", "3", "4", "5", "6",
		)
		dow_menu.grid(row=4, column=1, sticky=tk.W, pady=4)
		tk.Label(container, text="0=Mon, 1=Tue, 2=Wed, 3=Thu, 4=Fri, 5=Sat, 6=Sun").grid(
			row=4, column=2, sticky=tk.W, padx=6
		)

		self.add_labeled_entry(container, "Swipe Time", self.time, 5)
		self.add_labeled_entry(container, "Log Time", self.enter_time, 6, width=20)

		tk.Checkbutton(
			container,
			text="Insert log record when entry is granted",
			variable=self.log_granted,
		).grid(row=7, column=1, columnspan=2, sticky=tk.W, pady=4)

		buttons = tk.Frame(container)
		buttons.grid(row=8, column=0, columnspan=3, sticky=tk.W, pady=10)
		tk.Button(buttons, text="Check Entry", command=self.check_entry).pack(side=tk.LEFT)
		tk.Button(buttons, text="Use Current Time", command=self.use_current_time).pack(side=tk.LEFT, padx=6)
		tk.Button(buttons, text="Sample Allowed", command=self.sample_allowed).pack(side=tk.LEFT)
		tk.Button(buttons, text="Sample Denied", command=self.sample_denied).pack(side=tk.LEFT, padx=6)

		self.result = tk.Label(
			container,
			text="",
			width=36,
			height=2,
			font=("Arial", 16, "bold"),
			bg="white",
			relief=tk.SUNKEN,
		)
		self.result.grid(row=9, column=0, columnspan=3, sticky=tk.EW, pady=8)

		self.output = tk.Text(container, width=72, height=8, font=("Courier New", 10))
		self.output.grid(row=10, column=0, columnspan=3, sticky=tk.NSEW)
		container.rowconfigure(10, weight=1)
		container.columnconfigure(1, weight=1)

		tk.Label(container, textvariable=self.status).grid(row=11, column=0, columnspan=3, sticky=tk.W, pady=6)

	def add_labeled_entry(self, parent, label, variable, row, width=14):
		tk.Label(parent, text=label).grid(row=row, column=0, sticky=tk.W, pady=4)
		tk.Entry(parent, textvariable=variable, width=width).grid(row=row, column=1, sticky=tk.W, pady=4)

	def browse_db(self):
		global DBNAME
		filename = filedialog.askopenfilename(
			title="Choose SQLite database",
			filetypes=[("SQLite database", "*.db *.sqlite *.sqlite3"), ("All files", "*.*")]
		)
		if filename:
			self.dbname.set(filename)
			DBNAME = filename

	def use_current_time(self):
		now = datetime.now()
		self.dow.set(str(now.weekday()))
		self.time.set(now.strftime("%H:%M"))
		self.enter_time.set(now.strftime("%Y-%m-%d %H:%M"))

	def sample_allowed(self):
		self.buildingid.set("17")
		self.roomid.set("1028")
		self.userid.set("1007")
		self.dow.set("5")
		self.time.set("9:01")
		self.enter_time.set(datetime.now().strftime("%Y-%m-%d %H:%M"))

	def sample_denied(self):
		self.buildingid.set("17")
		self.roomid.set("1028")
		self.userid.set("1007")
		self.dow.set("5")
		self.time.set("7:59")
		self.enter_time.set(datetime.now().strftime("%Y-%m-%d %H:%M"))

	def check_entry(self):
		global DBNAME
		DBNAME = self.dbname.get()
		try:
			allowed = canEnter(
				self.buildingid.get(),
				self.roomid.get(),
				self.userid.get(),
				self.dow.get(),
				self.time.get(),
			)
			if allowed:
				self.show_result("ENTRY PERMITTED", "white", "green")
				self.status.set("Access granted")
				if self.log_granted.get():
					insert_log(
						as_int(self.buildingid.get(), "Building id"),
						as_int(self.roomid.get(), "Room id"),
						as_int(self.userid.get(), "User/person id"),
						self.enter_time.get(),
					)
					self.status.set("Access granted and log record inserted")
			else:
				self.show_result("ENTRY DENIED", "white", "red")
				self.status.set("Access denied")
			self.write_transcript(allowed)
		except Exception as exc:
			self.show_result("ERROR", "white", "orange")
			self.status.set("Check failed")
			messagebox.showerror("Door entry error", str(exc))

	def show_result(self, text, fg, bg):
		self.result.config(text=text, fg=fg, bg=bg)

	def write_transcript(self, allowed):
		line = (
			f"result={'PERMITTED' if allowed else 'DENIED'} | "
			f"person={self.userid.get()} | building={self.buildingid.get()} | "
			f"room={self.roomid.get()} | dow={self.dow.get()} | time={self.time.get()} | "
			f"log_time={self.enter_time.get()}\n"
		)
		self.output.insert(tk.END, line)
		self.output.see(tk.END)


def main():
	root = tk.Tk()
	EnterRoomApp(root)
	root.mainloop()


if __name__ == "__main__":
	main()
