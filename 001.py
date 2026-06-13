import time
import socket
import select
import sys
import json
from chat_utils import *
import client_state_machine as csm
from tkinter import *

import threading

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
        GUI_client.configure(background="white")

        label = Label(GUI_client, text="starting server...", bg="black", fg="green", font="none 12 bold")
        label.grid(row=1, column=0, sticky=W)
        self.text_display = Text(GUI_client, wrap=WORD, bg="black", fg="green", font="none 12 bold")
        self.text_display.grid(row=self.line, column=0, sticky=W)

        self.entry = Entry(GUI_client)
        self.entry.grid(row=self.line, column=0, sticky=S)
        self.entry.bind("<Return>", self.send_message_enter)  # Bind Enter key press event
        self.entry_button = Button(GUI_client, text="Send", command=self.send_message_button)
        self.entry_button.grid(row=self.line, column=1, sticky=W)

        self.line += 1

    def send_message_enter(self, event):
        # This method is called when the Enter key is pressed in the entry widget
        self.send_message()

    def send_message_button(self):
        # This method is called when the "Send" button is clicked
        self.send_message()

    def send_message(self):
        # Get text from entry widget and send it
        self.input_text = self.entry.get()
        self.send(self.input_text)
        self.entry.delete(0, END)  # Clear entry widget after sending
        self.text_display.insert(END, self.input_text + "\n")  # Display sent message in text display

    def quit(self):
        self.socket.shutdown(socket.SHUT_RDWR)
        self.socket.close()

    def get_name(self):
        return self.name

    def init_chat(self):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        svr = SERVER if self.args.d == None else (self.args.d, CHAT_PORT)
        self.socket.connect(svr)
        self.sm = csm.ClientSM(self.socket)
        reading_thread = threading.Thread(target=self.read_input)
        reading_thread.daemon = True
        reading_thread.start()
    def read_input(self):
        while True:
            text = self.input_text
            if text:
                self.user_input.append(text)
                self.input_text=""
                self.entry.delete(0, END)
            time.sleep(0.1)  # Add a short delay to avoid busy-waiting
    def shutdown_chat(self):
        pass

    def send(self, msg):
        mysend(self.socket, msg)

    def recv(self):
        return myrecv(self.socket)

    def get_msgs(self):
        read, write, error = select.select([self.socket], [], [], 0)
        my_msg = ''
        peer_msg = []
        if self.user_input:
            my_msg = self.user_input.pop(0)
        if self.socket in read:
            peer_msg = self.recv()
        return my_msg, peer_msg

    def output(self):
        if len(self.system_msg) > 0:
            print(self.system_msg)
            self.text_display.insert(END, self.system_msg + "\n")
            self.system_msg = ''

    def login(self):
        my_msg, peer_msg = self.get_msgs()
        if len(my_msg) > 0:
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

    def print_instructions(self):
        self.system_msg += menu

    def run_chat(self):
        self.init_chat()
        self.system_msg += 'Welcome to ICS chat\n'
        self.system_msg += 'Please enter your name: '
        self.output()
        while not self.login():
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

if __name__ == "__main__":
    client = Client(None)
    client.disp()
    client.run_chat()
