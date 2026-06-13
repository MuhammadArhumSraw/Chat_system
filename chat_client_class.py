import time
import socket
import select
import sys
import json
import random
from tkinter import *
import threading
import os
from chat_utils import *
import client_state_machine as csm

GUI_client = Tk()


class Client:
    def __init__(self, args):
        self.peer = ''
        self.user_input = []
        self.state = S_OFFLINE
        self.system_msg = ''
        self.local_msg = ''
        self.peer_msg = ''
        self.args = args
        self.line = 1
        self.input_text = ""

    def disp(self):
        GUI_client.title("CHAT BOX")
        GUI_client.configure(background="#2C3E50")  # Adjusting background color
        self.text_display = Text(GUI_client, wrap=WORD, bg="#34495E", fg="#ECF0F1", font="none 12 bold")  # Adjusting text display colors
        self.text_display.grid(row=self.line, column=0, columnspan=2, sticky="nsew", padx=5, pady=5)  # Adjusting grid layout and padding
        self.text_display.config(state=DISABLED)

        self.entry = Entry(GUI_client, bg="#34495E", fg="#ECF0F1", insertbackground="#ECF0F1")  # Adjusting entry colors
        self.entry.grid(row=self.line + 1, column=0, sticky="ew", padx=5, pady=5)  # Adjusting grid layout and padding
        self.entry.bind("<Return>", self.send_message_enter)
        self.entry_button = Button(GUI_client, text="Send", command=self.send_message_button, bg="#16A085", fg="#ECF0F1")  # Adjusting button colors
        self.entry_button.grid(row=self.line + 1, column=1, sticky="ew", padx=5, pady=5)  # Adjusting grid layout and padding

        buttons = [
            ("History", lambda k="h": self.press_key("h")),
            ("Time", lambda k="time": self.press_keys_and_enter("time")),
            ("Friends", lambda k="who": self.press_keys_and_enter("who")),
            ("Poem", lambda k="p": self.press_keys_and_enter("p" + str(random.randint(1, 109)))),
            ("Exit", lambda k="h": self.press_key("q")),
        ]

        image_path = 'keyboard_image.png'  # Ensure this path is correct
        if os.path.exists(image_path):
            photo = PhotoImage(file=image_path)
            photo = photo.subsample(1, 3)  # Adjust these numbers to scale down the image
            label_image = Label(GUI_client, image=photo, bg="white")
            label_image.image = photo  # Keep a reference!
            label_image.grid(row=3, column=0, rowspan=4, sticky='ew')

        for i, (text, command) in enumerate(buttons):
            button = Button(GUI_client, text=text, command=command, bg="#16A085", fg="#ECF0F1")  # Adjusting button colors
            button.grid(row=self.line + 2 + i, column=1, sticky="ew", padx=5, pady=5)  # Adjusting grid layout and padding

        self.scrollbar = Scrollbar(GUI_client, command=self.text_display.yview)
        self.scrollbar.grid(row=self.line, column=2, rowspan=2, sticky="ns", padx=(0, 10))  # Adjusting grid layout
        self.text_display.config(yscrollcommand=self.scrollbar.set)

        self.scroll_to_bottom()

    def press_key(self, key):
        GUI_client.event_generate(f'<KeyPress-{key}>')
        GUI_client.event_generate('<KeyPress-Return>')

    def press_keys_and_enter(self, keys):
        for key in keys:
            GUI_client.event_generate(f'<KeyPress-{key}>')
        GUI_client.event_generate('<KeyPress-Return>')

    def scroll_to_bottom(self):
        self.text_display.yview_moveto(1.0)

    def send_message_enter(self, event):
        self.send_message()

    def send_message_button(self):
        self.send_message()

    def send_message(self):
        self.input_text = self.entry.get()
        self.user_input.append(self.input_text)
        self.entry.delete(0, END)

        # Display the user's own message locally
        self.text_display.config(state=NORMAL)
        self.text_display.insert(END, "You: " + self.input_text + "\n")
        self.text_display.config(state=DISABLED)
        self.scroll_to_bottom()

    def quit(self):
        self.socket.shutdown(socket.SHUT_RDWR)
        self.socket.close()

    def get_name(self):
        return self.name

    def init_chat(self):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        svr = SERVER if self.args.d is None else (self.args.d, CHAT_PORT)
        self.socket.connect(svr)
        self.sm = csm.ClientSM(self.socket)
        reading_thread = threading.Thread(target=self.read_input)
        reading_thread.daemon = True
        reading_thread.start()

    def shutdown_chat(self):
        return

    def send(self, msg):
        mysend(self.socket, msg)

    def recv(self):
        return myrecv(self.socket)

    def get_msgs(self):
        read, write, error = select.select([self.socket], [], [], 0)
        my_msg = ''
        peer_msg = []

        if len(self.user_input) > 0:
            my_msg = self.user_input.pop(0)
        if self.socket in read:
            peer_msg = self.recv()
        return my_msg, peer_msg

    def output(self):
        if len(self.system_msg) > 0:
            self.text_display.config(state=NORMAL)
            self.text_display.insert(END, self.system_msg + "\n")
            self.text_display.config(state=DISABLED)
            self.scroll_to_bottom()

            self.system_msg = ''

    def login(self):
        my_msg, peer_msg = self.get_msgs()
        if len(my_msg) > 0:
            self.system_msg = my_msg
            self.output()
            self.name = my_msg
            msg = json.dumps({"action": "login", "name": self.name})
            self.send(msg)
            response = json.loads(self.recv())
            if response["status"] == 'ok':
                self.state = S_LOGGEDIN
                self.sm.set_state(S_LOGGEDIN)
                self.sm.set_myname(self.name)
                self.print_instructions()
                return True
            elif response["status"] == 'duplicate':
                self.system_msg += 'Duplicate username, try again'
                return False
        else:
            return False

    def read_input(self):
        while True:
            text = sys.stdin.readline()[:-1]
            self.user_input.append(text)

    def print_instructions(self):
        self.system_msg += menu

    def run_chat(self):
        self.init_chat()
        self.system_msg += 'Welcome to ICS chat\n'
        self.system_msg += 'Please enter your name: '
        self.output()
        while self.login() != True:
            self.output()
        self.system_msg += 'Welcome, ' + self.get_name() + '!'
        self.output()
        while self.sm.get_state() != S_OFFLINE:
            self.proc()
            self.output()
            time.sleep(CHAT_WAIT)
        self.quit()

    def proc(self):
        my_msg, peer_msg = self.get_msgs()
        self.system_msg += self.sm.proc(my_msg, peer_msg)


# Example usage (adjust args as necessary):
# client = Client(args)
# client.disp()
# client.run_chat()
