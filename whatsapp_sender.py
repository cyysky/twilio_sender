#!/usr/bin/env python3
"""
WhatsApp Messenger with GUI
Supports text, images, PDFs, and media files
"""

import os
import sys

# MUST be set BEFORE importing tkinter
os.environ['XLIB_NO_OVERRIDE'] = '1'
os.environ['QT_X11_NO_MITSHM'] = '1'
os.environ['_X11_NO_MITSHM'] = '1'
os.environ['_MITSHM'] = '0'
os.environ['GDK_BACKEND'] = 'x11'
os.environ['LIBGL_ALWAYS_SOFTWARE'] = '1'

# Initialize X11 threads before any GUI imports
import ctypes
try:
    libX11 = ctypes.CDLL('libX11.so.6')
    libX11.XInitThreads()
except Exception:
    pass

import json
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from dotenv import load_dotenv
from twilio.rest import Client

# Load environment variables
load_dotenv()


class WhatsAppSender:
    def __init__(self):
        self.account_sid = os.getenv('TWILIO_ACCOUNT_SID')
        self.auth_token = os.getenv('TWILIO_AUTH_TOKEN')
        self.twilio_number = os.getenv('TWILIO_PHONE_NUMBER')
        self.phonebook_file = 'phonebook.json'
        self.contacts = []

        if not all([self.account_sid, self.auth_token, self.twilio_number]):
            raise ValueError("Missing Twilio credentials in .env file")

        self.client = Client(self.account_sid, self.auth_token)
        self.load_phonebook()

    def load_phonebook(self):
        """Load contacts from phonebook.json"""
        if os.path.exists(self.phonebook_file):
            try:
                with open(self.phonebook_file, 'r') as f:
                    data = json.load(f)
                    self.contacts = data.get('contacts', [])
            except (json.JSONDecodeError, IOError) as e:
                print(f"Error loading phonebook: {e}")
                self.contacts = []

    def save_phonebook(self):
        """Save contacts to phonebook.json"""
        try:
            with open(self.phonebook_file, 'w') as f:
                json.dump({'contacts': self.contacts}, f, indent=2)
            return True
        except IOError as e:
            print(f"Error saving phonebook: {e}")
            return False

    def add_contact(self, name, phone):
        """Add a new contact"""
        self.contacts.append({'name': name, 'phone': phone})
        return self.save_phonebook()

    def delete_contact(self, index):
        """Delete a contact by index"""
        if 0 <= index < len(self.contacts):
            del self.contacts[index]
            return self.save_phonebook()
        return False

    def send_message(self, to_number, message, media_url=None):
        """Send WhatsApp message with optional media"""
        try:
            # Format number for WhatsApp
            if not to_number.startswith('whatsapp:'):
                to_number = f"whatsapp:{to_number}"

            from_number = f"whatsapp:{self.twilio_number}"

            message_params = {
                'from_': from_number,
                'body': message,
                'to': to_number
            }

            if media_url:
                message_params['media_url'] = media_url

            msg = self.client.messages.create(**message_params)
            return True, msg.sid
        except Exception as e:
            return False, str(e)


class WhatsAppGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("WhatsApp Messenger")
        self.root.geometry("700x800")
        self.root.minsize(600, 700)

        try:
            self.sender = WhatsAppSender()
        except ValueError as e:
            messagebox.showerror("Error", str(e))
            root.destroy()
            return

        self.selected_media = None
        self.create_widgets()
        self.refresh_contacts()

    def create_widgets(self):
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        # Title
        title_label = ttk.Label(main_frame, text="WhatsApp Messenger", font=('Arial', 16, 'bold'))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 10))

        # Notebook for tabs
        notebook = ttk.Notebook(main_frame)
        notebook.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))
        main_frame.rowconfigure(1, weight=1)
        main_frame.columnconfigure(0, weight=1)

        # Send Message Tab
        send_frame = ttk.Frame(notebook, padding="10")
        notebook.add(send_frame, text="Send Message")

        # Contact selection
        ttk.Label(send_frame, text="Select Contact:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.contact_var = tk.StringVar()
        self.contact_combo = ttk.Combobox(send_frame, textvariable=self.contact_var, state="readonly", width=40)
        self.contact_combo.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=5)
        self.contact_combo.bind('<<ComboboxSelected>>', self.on_contact_select)

        # Manual number entry
        ttk.Label(send_frame, text="Or Enter Number:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.number_entry = ttk.Entry(send_frame, width=40)
        self.number_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Label(send_frame, text="Format: +1234567890").grid(row=2, column=1, sticky=tk.W)

        # Message
        ttk.Label(send_frame, text="Message:").grid(row=3, column=0, sticky=tk.NW, pady=5)
        self.message_text = tk.Text(send_frame, width=40, height=8, wrap=tk.WORD)
        self.message_text.grid(row=3, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)

        # Media selection
        ttk.Label(send_frame, text="Media:").grid(row=4, column=0, sticky=tk.W, pady=5)
        media_frame = ttk.Frame(send_frame)
        media_frame.grid(row=4, column=1, sticky=(tk.W, tk.E), pady=5)

        self.media_label = ttk.Label(media_frame, text="No file selected")
        self.media_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        browse_btn = ttk.Button(media_frame, text="Browse", command=self.browse_media)
        browse_btn.pack(side=tk.RIGHT, padx=(5, 0))

        clear_btn = ttk.Button(media_frame, text="Clear", command=self.clear_media)
        clear_btn.pack(side=tk.RIGHT, padx=(5, 0))

        # Media URL option
        ttk.Label(send_frame, text="Or Media URL:").grid(row=5, column=0, sticky=tk.W, pady=5)
        self.media_url_entry = ttk.Entry(send_frame, width=40)
        self.media_url_entry.grid(row=5, column=1, sticky=(tk.W, tk.E), pady=5)

        # Send button
        send_btn = ttk.Button(send_frame, text="Send Message", command=self.send_message)
        send_btn.grid(row=6, column=0, columnspan=2, pady=20)

        # Status
        self.status_label = ttk.Label(send_frame, text="", foreground="green")
        self.status_label.grid(row=7, column=0, columnspan=2)

        send_frame.columnconfigure(1, weight=1)
        send_frame.rowconfigure(3, weight=1)

        # Phone Book Tab
        phone_frame = ttk.Frame(notebook, padding="10")
        notebook.add(phone_frame, text="Phone Book")

        # Contact list
        ttk.Label(phone_frame, text="Contacts:", font=('Arial', 12, 'bold')).grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 10))

        # Treeview for contacts
        columns = ('name', 'phone')
        self.tree = ttk.Treeview(phone_frame, columns=columns, show='headings', height=15)
        self.tree.heading('name', text='Name')
        self.tree.heading('phone', text='Phone Number')
        self.tree.column('name', width=200)
        self.tree.column('phone', width=250)
        self.tree.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Scrollbar
        scrollbar = ttk.Scrollbar(phone_frame, orient=tk.VERTICAL, command=self.tree.yview)
        scrollbar.grid(row=1, column=2, sticky=(tk.N, tk.S))
        self.tree.configure(yscrollcommand=scrollbar.set)

        # Buttons frame
        btn_frame = ttk.Frame(phone_frame)
        btn_frame.grid(row=2, column=0, columnspan=2, pady=10)

        ttk.Button(btn_frame, text="Delete Selected", command=self.delete_contact).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Refresh", command=self.refresh_contacts).pack(side=tk.LEFT, padx=5)

        # Add contact form
        ttk.Label(phone_frame, text="Add New Contact", font=('Arial', 12, 'bold')).grid(row=3, column=0, columnspan=2, sticky=tk.W, pady=(20, 10))

        ttk.Label(phone_frame, text="Name:").grid(row=4, column=0, sticky=tk.W, pady=5)
        self.new_name_entry = ttk.Entry(phone_frame, width=30)
        self.new_name_entry.grid(row=4, column=1, sticky=tk.W, pady=5)

        ttk.Label(phone_frame, text="Phone:").grid(row=5, column=0, sticky=tk.W, pady=5)
        self.new_phone_entry = ttk.Entry(phone_frame, width=30)
        self.new_phone_entry.grid(row=5, column=1, sticky=tk.W, pady=5)
        ttk.Label(phone_frame, text="Format: +1234567890").grid(row=6, column=1, sticky=tk.W)

        ttk.Button(phone_frame, text="Add Contact", command=self.add_contact).grid(row=7, column=0, columnspan=2, pady=15)

        phone_frame.columnconfigure(1, weight=1)
        phone_frame.rowconfigure(1, weight=1)

    def refresh_contacts(self):
        """Refresh the contact list"""
        self.sender.load_phonebook()

        # Update combobox
        contact_list = [f"{c['name']} ({c['phone']})" for c in self.sender.contacts]
        self.contact_combo['values'] = contact_list

        # Update treeview
        for item in self.tree.get_children():
            self.tree.delete(item)
        for contact in self.sender.contacts:
            self.tree.insert('', tk.END, values=(contact['name'], contact['phone']))

    def on_contact_select(self, event):
        """Handle contact selection"""
        selection = self.contact_var.get()
        if selection:
            # Extract phone number from selection
            phone = selection.split('(')[-1].rstrip(')')
            self.number_entry.delete(0, tk.END)
            self.number_entry.insert(0, phone)

    def browse_media(self):
        """Open file dialog to select media"""
        filetypes = [
            ('Image files', '*.png *.jpg *.jpeg *.gif *.bmp'),
            ('PDF files', '*.pdf'),
            ('Video files', '*.mp4 *.avi *.mov'),
            ('Audio files', '*.mp3 *.wav *.ogg'),
            ('All files', '*.*')
        ]
        filename = filedialog.askopenfilename(
            title="Select Media File",
            filetypes=filetypes
        )
        if filename:
            self.selected_media = filename
            self.media_label.config(text=os.path.basename(filename))

    def clear_media(self):
        """Clear selected media"""
        self.selected_media = None
        self.media_label.config(text="No file selected")
        self.media_url_entry.delete(0, tk.END)

    def add_contact(self):
        """Add a new contact"""
        name = self.new_name_entry.get().strip()
        phone = self.new_phone_entry.get().strip()

        if not name or not phone:
            messagebox.showwarning("Warning", "Please enter both name and phone number")
            return

        if not phone.startswith('+'):
            messagebox.showwarning("Warning", "Phone number must start with + and country code")
            return

        if self.sender.add_contact(name, phone):
            messagebox.showinfo("Success", f"Contact '{name}' added successfully")
            self.new_name_entry.delete(0, tk.END)
            self.new_phone_entry.delete(0, tk.END)
            self.refresh_contacts()
        else:
            messagebox.showerror("Error", "Failed to save contact")

    def delete_contact(self):
        """Delete selected contact"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a contact to delete")
            return

        index = self.tree.index(selection[0])
        if messagebox.askyesno("Confirm", "Are you sure you want to delete this contact?"):
            if self.sender.delete_contact(index):
                messagebox.showinfo("Success", "Contact deleted successfully")
                self.refresh_contacts()
            else:
                messagebox.showerror("Error", "Failed to delete contact")

    def send_message(self):
        """Send the WhatsApp message"""
        to_number = self.number_entry.get().strip()
        message = self.message_text.get('1.0', tk.END).strip()
        media_url = self.media_url_entry.get().strip()

        if not to_number:
            messagebox.showwarning("Warning", "Please select a contact or enter a phone number")
            return

        if not message and not self.selected_media and not media_url:
            messagebox.showwarning("Warning", "Please enter a message or select media")
            return

        # Handle local file upload
        final_media_url = media_url
        if self.selected_media:
            # For local files, you need to host them publicly or use Twilio Assets
            # This is a placeholder - in production, upload to a public URL or use Twilio Assets
            messagebox.showinfo(
                "Info",
                "Local files need to be hosted publicly.\n"
                "Please use a public URL or upload to Twilio Assets.\n"
                "For testing, you can use a direct link to an image/PDF online."
            )
            return

        # Send message
        self.status_label.config(text="Sending...", foreground="blue")
        self.root.update()

        success, result = self.sender.send_message(to_number, message, final_media_url if final_media_url else None)

        if success:
            self.status_label.config(text=f"Message sent! SID: {result[:20]}...", foreground="green")
            messagebox.showinfo("Success", f"Message sent successfully!\nMessage SID: {result}")
            # Clear fields
            self.message_text.delete('1.0', tk.END)
            self.clear_media()
        else:
            self.status_label.config(text=f"Failed: {result}", foreground="red")
            messagebox.showerror("Error", f"Failed to send message:\n{result}")


def main():
    root = tk.Tk()
    app = WhatsAppGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
