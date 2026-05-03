#--------------------topcode, do not change!--------------------
from  tkinter import *
from tkinter.scrolledtext import ScrolledText
import tkinter.messagebox as box
import tkinter.simpledialog as simpledialog
import tkinter.filedialog as filedialog
import sys
import math
import functools


#--------------------common helper functions, do not change!--------------------
def settext(widget, newtext):
	'''
		This is how you change text in a widget.  What it does varies depending on the widget.
		Always give a string as the second parameter, even if you want to just put a number in it.
	'''
	if isinstance(widget, ScrolledText):
		widget.text.delete('1.0', END)
		widget.text.insert('1.0', newtext)
		widget.text.mark_set(INSERT, '1.0')

	elif type(widget) == Text:
		widget.delete('1.0', END)
		widget.insert('1.0', newtext)

	elif type(widget) == Entry:
		widget.delete(0,END)
		widget.insert(0,newtext)

	elif type(widget) == Label:
		widget['text'] = newtext

	elif type(widget) == Button:
		widget.config(text=newtext)

	elif type(widget) == Checkbutton:
		widget.config(text=newtext)

	elif type(widget) == Scale:
		widget['label'] = newtext

	elif type(widget) == Listbox:
		widget.delete(0,END)
		if type(newtext) == list:
			for string in newtext:
				widget.insert(END,string)
		elif type(newtext) == str:
			for string in newtext.split('\n'):
				widget.insert(END,string)

	elif type(widget) == Menubutton:
		widget['text'] = newtext

def gettext(widget):
	'''
		This gets the contents of a widget and returns a string.  If it is a label, it just returns the label text.
		If it is a button, it returns the text on the face of the button.  If it is a list or checkbox, it returns the
		string that is currently selected.
	'''
	if isinstance(widget, ScrolledText):
		return widget.text.get('1.0', END+'-1c')

	elif type(widget) == Text:
		return widget.get('1.0', END+'-1c')

	elif type(widget) == Entry:
		return widget.get()

	elif type(widget) == Label:
		return widget.cget('text')

	elif type(widget) == Button:
		return widget['text']

	elif type(widget) == Checkbutton:
		return widget.cget('text')

	elif type(widget) == Scale:
		return widget['label']

	elif type(widget) == Listbox:
		return list(widget.get(0,END))

	elif type(widget) == Menubutton:
		return widget['text']

def appendtext(widget, newtext):
	'''
		This sets the text by first getting the current text and appending to the end.
		It does not automatically insert a newline or any spaces.  You should do that yourself, if desired.
	'''
	current_text = gettext(widget)
	settext(widget, current_text + newtext)

def popup(msg):
	'''
		Use this to display a quick message to the user.  Just give it a string.
	'''
	box.showinfo('msg', msg)

def askforstring(prompt):
	'''
		Use this to get a string from the user.  The prompt is what is displayed on the dialog box.
	'''
	return simpledialog.askstring('request for input', prompt)

def askforyesno(prompt):
	'''
		Use this to get a String response from the user.  It is either yes or no.
		Notice, the type of the returned object is str, not boolean!
		The prompt is what is displayed on the dialog box.
	'''
	return box.askquestion('request for yes/no', prompt)

def getselected(somelistbox):
	'''
		Use this to get the currently selected text from a listbox.
	'''
	if type(somelistbox) == Listbox:
		try:
			return somelistbox.get(somelistbox.curselection()[0])
		except:
			return ''
	else:
		return somelistbox.getselected()

def readFile(filename):
	'''
		Read contents of file whose name is filename, and return it.
		Return empty string on error.
	'''
	try:
		f = open(filename,'r')
		text = f.read()
		f.close()
		return text
	except:
		print('Error in readfile:  filename='+filename)
		return ''

def writeFile(filename, text):
	'''
		Write contents into file whose name is filename.
		Return False on error, True on success
	'''
	try:
		f = open(filename,'w')
		f.write(text)
		f.close()
		return True
	except:
		print('Error in writefile:  filename='+filename)
		return False

def exists(filename):
	'''
		Return True if file named filename exists
	'''
	return os.path.isfile(filename)


#--------------------modulecode, do not change!--------------------

##%MODULECODE
import os, sys, os.path
import tkinter
import tkinter.filedialog
from tkinter.filedialog import askopenfilename,asksaveasfilename,askdirectory
import tkinter.messagebox as box
import tkinter.simpledialog as simpledialog
import tkinter.filedialog as filedialog
import traceback
from pathlib import Path
import datetime
import FileViewer
import sqlite3
import formattable2
import enterroom

def view():
	building = gettext(buildingTF)
	room = gettext(roomTF)
	person = gettext(personTF)
	attributesToShow = ["building_id", "room_id", "person_id", "authority_level", "start_time", "end_time"]
	query = None
	
	if building != "" and room != "" and person != "":
		query = f"select * from permissions where building_id={building} and room_id={room} and person_id={person}"

	elif building == "" and room == "" and person == "":
		query = f"select * from permissions"

	elif building == "" and room == "" and person != "":
		if person == "*":
			query = f"select distinct person_id from permissions order by person_id"
			attributesToShow = ["person_id"]
		else:
			query = f"select person_id from permissions where person_id={person}"

	elif building != "" and room == "" and person == "":
		if building == "*":
			query = f"select distinct building_id from permissions order by building_id"
			attributesToShow = ["building_id"]
		else:
			query = f"select building_id from permissions where building_id={building}"

	elif building != "" and room != "" and person == "":
		query = f"select * from permissions where building_id={building} and room_id={room}"
	
	else:
		popup("Invalid combination of fields. Please fill in: all three, none, only person, only building, or building+room.")
		return

	xprint(f"query={query}")
	runQuery(query, attributesToShow)
	
def runQuery(query, attributes):
	conn = sqlite3.connect("doorentry.db")
	cursor = conn.cursor()
	cursor.execute(query)
	results = cursor.fetchall()
	conn.close()
	return results

def check():
	building = gettext(buildingTF)
	room = gettext(roomTF)
	person = gettext(personTF)
	dow = gettext(dowCH)
	theTime = gettext(timeTF)
	entertime = gettext(enterTimeTF)
	if enterroom.canEnter(building, room, person, dow, theTime):
		permittedL.config(fg=("white"))
		settext(permittedL, "ENTRY PERMITTED")
		s = "Now you must make a log entry for this entry:\n"
		s += f"insert into log values ('{person}', '{building}', '{room}', '{entertime}')"
		popup(s)
	else:
		permittedL.config(fg=("red"))
		settext(permittedL, "Entry DENIED!")
	settext(enterTimeTF, getCurrentDateTime())

def getDow():
	dow = gettext(dowCH)
	dow = dow[0]
	settext(dowCH, dow)

def on_select(i):
	#popup("You selected "+str(i))
	settext(buildingCH, str(i))
	settext(buildingTF, str(i))

def populateBuildings():
	global buildingCH
	results = runQuery("select distinct building_id from permissions", None)
	roomlist = []
	for row in results:
		roomlist.append(row[0])

	buildingCH.menu = Menu(buildingCH, tearoff=0)
	buildingCH['menu'] = buildingCH.menu

	#items = ['1028', '25', '333']
	buildingCH.menu.delete(0,"end")
	i = 0
	for item in roomlist:
		if i == 0: settext(buildingCH, item)
		buildingCH.menu.add_command(
			label = item,
			command=lambda i=item: on_select(i)
                              )
		i += 1


def setupSample():
	sel = gettext(samplesCH)
	if sel == "Sample 1":
		settext(buildingTF, "17")
		settext(roomTF, "1028")
		settext(personTF, "1007")
		settext(dowCH, 5)
		settext(timeTF, "9:01")
	elif sel == "Sample 2":
		settext(buildingTF, "17")
		settext(roomTF, "1028")
		settext(personTF, "1007")
		settext(dowCH, 5)
		settext(timeTF, "7:59")
	elif sel == "Sample 3":
		settext(buildingTF, "25")
		settext(roomTF, "333")
		settext(personTF, "1007")
		settext(dowCH, 5)
		settext(timeTF, "17:00")

def getCurrentDateTime():
	dt = datetime.datetime.now()
	return datetime.datetime.strftime(dt, "%Y-%m-%d %H:%M")

def post_initialization():
	dt = datetime.datetime.now()
	dow = dt.weekday()
	xprint(f"dt={dt}   dow={dow}")
	printable_dt = datetime.datetime.strftime(dt, "%Y-%m-%d %H:%M   %A")
	settext(enterTimeTF, getCurrentDateTime())
	settext(currentDateTimeTF, printable_dt)
	populateBuildings()
	testing_var.set(1)

def xprint(*args):
	print(*args)
##%ENDCODE

def window_init():
     global root, canvas
     root=Tk()
     root.geometry("376x244")
     root.configure(background='#6666ff')
     root.title("Door Entry")

#--------------------internally defined widget classes, do not change!--------------------


#--------------------functions for widget event handlers, do not change!--------------------
def buildingCH_item_code():
    xprint("Boo!")
    #popup(gettext(xCH))

def buildingCH_respond(keycode):
     if keycode == 1:
          buildingCH.config(text='')
          for thing in buildingCH_varlist:
               thing.set(0)
          buildingCH_xvar1.set(1)
     xprint("Boo!")
#popup(gettext(xCH))
def populateBuildingsB_action_code():
    populateBuildings()

def checkB_action_code():
    check()

def dowCH_item_code():
    getDow()

def dowCH_respond(keycode):
     if keycode == 1:
          dowCH.config(text='0 = Mon')
          for thing in dowCH_varlist:
               thing.set(0)
          dowCH_xvar1.set(1)
     if keycode == 2:
          dowCH.config(text='1 = Tue')
          for thing in dowCH_varlist:
               thing.set(0)
          dowCH_xvar2.set(1)
     if keycode == 3:
          dowCH.config(text='2 = Wed')
          for thing in dowCH_varlist:
               thing.set(0)
          dowCH_xvar3.set(1)
     if keycode == 4:
          dowCH.config(text='3 = Thu')
          for thing in dowCH_varlist:
               thing.set(0)
          dowCH_xvar4.set(1)
     if keycode == 5:
          dowCH.config(text='4 = Fri')
          for thing in dowCH_varlist:
               thing.set(0)
          dowCH_xvar5.set(1)
     if keycode == 6:
          dowCH.config(text='5 = Sat')
          for thing in dowCH_varlist:
               thing.set(0)
          dowCH_xvar6.set(1)
     if keycode == 7:
          dowCH.config(text='6 = Sun')
          for thing in dowCH_varlist:
               thing.set(0)
          dowCH_xvar7.set(1)
     getDow()
def samplesCH_item_code():
    setupSample()

def samplesCH_respond(keycode):
     if keycode == 1:
          samplesCH.config(text='Sample 1')
          for thing in samplesCH_varlist:
               thing.set(0)
          samplesCH_xvar1.set(1)
     if keycode == 2:
          samplesCH.config(text='Sample 2')
          for thing in samplesCH_varlist:
               thing.set(0)
          samplesCH_xvar2.set(1)
     if keycode == 3:
          samplesCH.config(text='Sample 3')
          for thing in samplesCH_varlist:
               thing.set(0)
          samplesCH_xvar3.set(1)
     setupSample()


#--------------------Menu defs, do not change!--------------------


#--------------------extra class code, you can change this!--------------------
##%EXTRACLASSCODE

##%ENDCODE

def main():
     window_init()
     global component2BL
     global Button1_var
     global buildingTF
     global Button1_var
     global roomTF
     global label1L
     global Button1_var
     global personTF
     global label2L
     global component10BL
     global Button1_var
     global currentDateTimeTF
     global buildingCH_varlist
     global buildingCH_xvar1
     global buildingCH
     global populateBuildingsB
     global permittedL
     global checkB
     global label3L
     global Button1_var
     global timeTF
     global label4L
     global dowCH_varlist
     global dowCH_xvar1
     global dowCH_xvar2
     global dowCH_xvar3
     global dowCH_xvar4
     global dowCH_xvar5
     global dowCH_xvar6
     global dowCH_xvar7
     global dowCH
     global testing_var
     global testingCB
     global samplesCH_varlist
     global samplesCH_xvar1
     global samplesCH_xvar2
     global samplesCH_xvar3
     global samplesCH
     global Button1_var
     global enterTimeTF
     global label5L
#--------------------widget making code, do not change anything from here to the end of the file!--------------------
     component2BL = Label(root, text="Building:",width=57,height=22)
     component2BL.place(x=16,y=35, width=57, height=22)
     component2BL.config(font=("SansSerif", 10, 'normal'))
     component2BL.config(bg=root['bg'])
     component2BL.config(fg=("#ffffff"))
     Button1_var=StringVar()
     Button1_var.set("")
     buildingTF = Entry(root,width=60, textvariable=Button1_var)
     buildingTF.place(x=74,y=34, width=60, height=22)
     buildingTF.config(font=("SansSerif", 10, 'normal'))
     buildingTF.config(fg=("#000000"))
     buildingTF.config(bg=("#ffffff"))
     Button1_var=StringVar()
     Button1_var.set("")
     roomTF = Entry(root,width=60, textvariable=Button1_var)
     roomTF.place(x=74,y=59, width=60, height=22)
     roomTF.config(font=("SansSerif", 10, 'normal'))
     roomTF.config(fg=("#000000"))
     roomTF.config(bg=("#ffffff"))
     label1L = Label(root, text="Room:",width=47,height=22)
     label1L.place(x=26,y=59, width=47, height=22)
     label1L.config(font=("SansSerif", 10, 'normal'))
     label1L.config(bg=root['bg'])
     label1L.config(fg=("#ffffff"))
     Button1_var=StringVar()
     Button1_var.set("")
     personTF = Entry(root,width=60, textvariable=Button1_var)
     personTF.place(x=74,y=87, width=60, height=22)
     personTF.config(font=("SansSerif", 10, 'normal'))
     personTF.config(fg=("#000000"))
     personTF.config(bg=("#ffffff"))
     label2L = Label(root, text="Person:",width=60,height=22)
     label2L.place(x=12,y=87, width=60, height=22)
     label2L.config(font=("SansSerif", 10, 'normal'))
     label2L.config(bg=root['bg'])
     label2L.config(fg=("#ffffff"))
     component10BL = Label(root, text="Current Time:",width=95,height=20)
     component10BL.place(x=13,y=5, width=95, height=20)
     component10BL.config(font=("SansSerif", 10, 'normal'))
     component10BL.config(bg=root['bg'])
     component10BL.config(fg=("#ffffff"))
     Button1_var=StringVar()
     Button1_var.set("")
     currentDateTimeTF = Entry(root,width=204, textvariable=Button1_var)
     currentDateTimeTF.place(x=112,y=4, width=204, height=22)
     currentDateTimeTF.config(font=("SansSerif", 10, 'normal'))
     currentDateTimeTF.config(fg=("#000000"))
     currentDateTimeTF.config(bg=("#ffffff"))
     buildingCH = Menubutton(root, text='?')
     buildingCH.place(x=140,y=34, width=64, height=23)
     buildingCH.config(font=("SansSerif", 10, 'normal'))
     buildingCH.config(bg=("#ffff00"))
     buildingCH.config(fg=("#000000"))
     buildingCH.menu = Menu(buildingCH, tearoff=0)
     buildingCH['menu'] = buildingCH.menu
     buildingCH_varlist=[]
     buildingCH_xvar1=IntVar()
     buildingCH_varlist.append(buildingCH_xvar1)
     buildingCH.menu.add_checkbutton(label='',variable=buildingCH_xvar1, command=functools.partial(buildingCH_respond, 1))
     buildingCH.bind("<<ListboxSelect>>", (lambda event: buildingCH_item_code()))
     populateBuildingsB = Button(root, text="*",width=31,height=23,command=populateBuildingsB_action_code)
     populateBuildingsB.place(x=205,y=34, width=31, height=23)
     populateBuildingsB.config(font=("SansSerif", 10, 'normal'))
     populateBuildingsB.config(bg=("#ffffff"))
     populateBuildingsB.config(fg=("#000000"))
     permittedL = Label(root, text="",width=271,height=25)
     permittedL.place(x=71,y=122, width=271, height=25)
     permittedL.config(font=("SansSerif", 12, 'bold'))
     permittedL.config(bg=root['bg'])
     permittedL.config(fg=("#ff0000"))
     checkB = Button(root, text="Check",width=58,height=24,command=checkB_action_code)
     checkB.place(x=11,y=122, width=58, height=24)
     checkB.config(font=("SansSerif", 10, 'normal'))
     checkB.config(bg=("#00ff00"))
     checkB.config(fg=("#000000"))
     label3L = Label(root, text="Day of week:",width=77,height=22)
     label3L.place(x=232,y=187, width=77, height=22)
     label3L.config(font=("SansSerif", 9, 'normal'))
     label3L.config(bg=root['bg'])
     label3L.config(fg=("#ffffff"))
     Button1_var=StringVar()
     Button1_var.set("00:00")
     timeTF = Entry(root,width=60, textvariable=Button1_var)
     timeTF.place(x=88,y=211, width=60, height=22)
     timeTF.config(font=("SansSerif", 10, 'normal'))
     timeTF.config(fg=("#000000"))
     timeTF.config(bg=("#ffffff"))
     Button1_var.set("00:00")
     label4L = Label(root, text="Time:",width=47,height=22)
     label4L.place(x=38,y=211, width=47, height=22)
     label4L.config(font=("SansSerif", 10, 'normal'))
     label4L.config(bg=root['bg'])
     label4L.config(fg=("#ffffff"))
     dowCH = Menubutton(root, text='')
     dowCH.place(x=312,y=187, width=58, height=23)
     dowCH.config(font=("SansSerif", 10, 'normal'))
     dowCH.config(bg=("#ffffff"))
     dowCH.config(fg=("#000000"))
     dowCH.menu = Menu(dowCH, tearoff=0)
     dowCH['menu'] = dowCH.menu
     dowCH_varlist=[]
     dowCH_xvar1=IntVar()
     dowCH_varlist.append(dowCH_xvar1)
     dowCH.menu.add_checkbutton(label='0 = Mon',variable=dowCH_xvar1, command=functools.partial(dowCH_respond, 1))
     dowCH_xvar2=IntVar()
     dowCH_varlist.append(dowCH_xvar2)
     dowCH.menu.add_checkbutton(label='1 = Tue',variable=dowCH_xvar2, command=functools.partial(dowCH_respond, 2))
     dowCH_xvar3=IntVar()
     dowCH_varlist.append(dowCH_xvar3)
     dowCH.menu.add_checkbutton(label='2 = Wed',variable=dowCH_xvar3, command=functools.partial(dowCH_respond, 3))
     dowCH_xvar4=IntVar()
     dowCH_varlist.append(dowCH_xvar4)
     dowCH.menu.add_checkbutton(label='3 = Thu',variable=dowCH_xvar4, command=functools.partial(dowCH_respond, 4))
     dowCH_xvar5=IntVar()
     dowCH_varlist.append(dowCH_xvar5)
     dowCH.menu.add_checkbutton(label='4 = Fri',variable=dowCH_xvar5, command=functools.partial(dowCH_respond, 5))
     dowCH_xvar6=IntVar()
     dowCH_varlist.append(dowCH_xvar6)
     dowCH.menu.add_checkbutton(label='5 = Sat',variable=dowCH_xvar6, command=functools.partial(dowCH_respond, 6))
     dowCH_xvar7=IntVar()
     dowCH_varlist.append(dowCH_xvar7)
     dowCH.menu.add_checkbutton(label='6 = Sun',variable=dowCH_xvar7, command=functools.partial(dowCH_respond, 7))
     dowCH.bind("<<ListboxSelect>>", (lambda event: dowCH_item_code()))
     testing_var=IntVar()
     testingCB = Checkbutton(root, text="Testing", variable=testing_var)
     testingCB.config(bg=root['bg'])
     testingCB.place(x=12,y=154, width=105, height=23)
     samplesCH = Menubutton(root, text='Samples')
     samplesCH.place(x=135,y=153, width=104, height=24)
     samplesCH.config(font=("SansSerif", 10, 'normal'))
     samplesCH.config(bg=("#ffff00"))
     samplesCH.config(fg=("#000000"))
     samplesCH.menu = Menu(samplesCH, tearoff=0)
     samplesCH['menu'] = samplesCH.menu
     samplesCH_varlist=[]
     samplesCH_xvar1=IntVar()
     samplesCH_varlist.append(samplesCH_xvar1)
     samplesCH.menu.add_checkbutton(label='Sample 1',variable=samplesCH_xvar1, command=functools.partial(samplesCH_respond, 1))
     samplesCH_xvar2=IntVar()
     samplesCH_varlist.append(samplesCH_xvar2)
     samplesCH.menu.add_checkbutton(label='Sample 2',variable=samplesCH_xvar2, command=functools.partial(samplesCH_respond, 2))
     samplesCH_xvar3=IntVar()
     samplesCH_varlist.append(samplesCH_xvar3)
     samplesCH.menu.add_checkbutton(label='Sample 3',variable=samplesCH_xvar3, command=functools.partial(samplesCH_respond, 3))
     samplesCH.bind("<<ListboxSelect>>", (lambda event: samplesCH_item_code()))
     Button1_var=StringVar()
     Button1_var.set("")
     enterTimeTF = Entry(root,width=142, textvariable=Button1_var)
     enterTimeTF.place(x=88,y=186, width=142, height=22)
     enterTimeTF.config(font=("SansSerif", 10, 'normal'))
     enterTimeTF.config(fg=("#000000"))
     enterTimeTF.config(bg=("#ffffff"))
     label5L = Label(root, text="Entering at:",width=76,height=22)
     label5L.place(x=10,y=186, width=76, height=22)
     label5L.config(font=("SansSerif", 10, 'normal'))
     label5L.config(bg=root['bg'])
     label5L.config(fg=("#ffffff"))


     post_initialization()
     root.mainloop()

if __name__ == '__main__':
     main()
