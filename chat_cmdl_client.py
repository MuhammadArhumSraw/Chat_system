
from chat_client_class import *

def main():
    import argparse
    parser = argparse.ArgumentParser(description='chat client argument')
    parser.add_argument('-d', type=str, default=None, help='server IP addr')
    args = parser.parse_args()

    client = Client(args)
    client.disp()

    # Start chat client in a separate thread
    chat_thread = threading.Thread(target=client.run_chat)
    chat_thread.daemon = True
    chat_thread.start()
    
    # Start Tkinter main loop
    GUI_client.mainloop()

if __name__ == "__main__":
    main()
