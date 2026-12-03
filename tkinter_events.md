
Absolutely. Here's a consolidated reference for the event types you can use with Tkinter's widget.bind().
1. All Tk event types
These are the event types supported by Tk 8.6. The names are case-insensitive.

Event type	Description
Activate	Window or application becomes active
ButtonPress	A mouse button is pressed
ButtonRelease	A mouse button is released
Circulate	Window stacking order changes
Colormap	Window colour map changes
Configure	Window is resized, moved or reconfigured
Deactivate	Window or application becomes inactive
Destroy	Window is destroyed
Enter	Mouse pointer enters a window
Expose	Window needs to be redrawn
FocusIn	Widget or window receives keyboard focus
FocusOut	Widget or window loses keyboard focus
Gravity	Window moves due to a parent window's resizing
KeyPress	A keyboard key is pressed
KeyRelease	A keyboard key is released
Leave	Mouse pointer leaves a window
Map	Window becomes visible
Motion	Mouse pointer moves
MouseWheel	Mouse wheel is scrolled
Property	Window property changes
Reparent	Window is moved to a different parent
Unmap	Window becomes hidden
Visibility	Window visibility changes


2. Common event patterns
These are convenient patterns you can use directly in bind().

Event pattern	Description
<Button-1>	Left mouse button pressed
<Button-2>	Middle mouse button pressed
<Button-3>	Right mouse button pressed
<Button-4>	Mouse button 4 pressed (often scroll up on Linux)
<Button-5>	Mouse button 5 pressed (often scroll down on Linux)
<ButtonRelease-1>	Left mouse button released
<Double-Button-1>	Double left-click
<Triple-Button-1>	Triple left-click
<Motion>	Mouse movement
<B1-Motion>	Mouse movement while holding left button
<B2-Motion>	Mouse movement while holding middle button
<B3-Motion>	Mouse movement while holding right button
<Enter>	Mouse enters widget
<Leave>	Mouse leaves widget
<MouseWheel>	Mouse wheel movement
<KeyPress>	Any key pressed
<KeyRelease>	Any key released
<Return>	Enter key pressed
<Escape>	Escape key pressed
<BackSpace>	Backspace pressed
<Delete>	Delete pressed
<Tab>	Tab pressed
<space>	Space pressed
<Up>	Up arrow pressed
<Down>	Down arrow pressed
<Left>	Left arrow pressed
<Right>	Right arrow pressed
<Home>	Home pressed
<End>	End pressed
<Prior>	Page Up pressed
<Next>	Page Down pressed
<FocusIn>	Widget receives focus
<FocusOut>	Widget loses focus
<Configure>	Widget changes size or position
<Destroy>	Widget is destroyed


3. Keyboard modifiers
You can combine modifiers with keyboard and mouse events.
Modifier	Description
Control	Ctrl key
Shift	Shift key
Alt	Alt key
Meta	Meta key
Double	Double occurrence
Triple	Triple occurrence
Examples:
widget.bind("<Control-s>", callback)widget.bind("<Control-Shift-s>", callback)widget.bind("<Alt-F4>", callback)widget.bind("<Shift-Button-1>", callback)widget.bind("<Control-Button-1>", callback)widget.bind("<Double-Button-1>", callback)


4. Special keyboard keys
You can bind to individual keys using their key names.
Category	Key names
Function keys	F1 through F12
Arrow keys	Up, Down, Left, Right
Navigation	Home, End, Prior, Next
Editing	Insert, Delete, BackSpace
Control	Return, Escape, Tab, space
Lock keys	Caps_Lock, Num_Lock, Scroll_Lock
Modifiers	Shift_L, Shift_R, Control_L, Control_R, Alt_L, Alt_R
You can also bind to ordinary characters:
widget.bind("<a>", callback)widget.bind("<1>", callback)widget.bind("<question>", callback)


5. Mouse wheel differences
Mouse wheel handling differs between operating systems.
Operating system	Event	Typical event.delta
Windows	<MouseWheel>	120 or -120
macOS	<MouseWheel>	Platform-dependent increments
Linux	<Button-4>	Scroll up
Linux	<Button-5>	Scroll down
For Windows, for example:
def onMouseWheel(event):    print(event.delta)widget.bind("<MouseWheel>", onMouseWheel)


6. Event object attributes
When an event occurs, Tkinter passes a tk.Event object to your callback.

Some useful attributes:
Attribute	Description
event.type	Event type
event.widget	Widget that received the event
event.x	Mouse X coordinate relative to widget
event.y	Mouse Y coordinate relative to widget
event.x_root	Mouse X coordinate relative to screen
event.y_root	Mouse Y coordinate relative to screen
event.num	Mouse button number
event.delta	Mouse wheel movement
event.char	Character associated with keyboard event
event.keysym	Key symbol, e.g. "Return"
event.keycode	Platform-specific key code
event.state	Modifier/button state bitmask
event.width	Width during a configure event
event.height	Height during a configure event

For your FileView widget, the events you'll probably use most are:
- <Button-1> — select a file.
- <Double-Button-1> — open a file.
- <Enter> — apply a hover style.
- <Leave> — remove a hover style.
- <Button-3> — show a context menu.
- <B1-Motion> — potentially implement drag-and-drop behaviour.

One distinction: the first table lists Tk event types, while the second lists convenient event patterns. Not every theoretical event type is meaningful for every widget or operating system.
