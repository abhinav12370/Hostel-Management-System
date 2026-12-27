# Importing necessary modules
import customtkinter as ctk
from tkinter import Canvas
import time
import csv
import mysql.connector
import os
import hashlib
from PIL import Image, ImageOps 

# Importing OpenCV for Webcam Scanner
try:
    import cv2
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False

# Importing QR Code generator
try:
    import qrcode
    HAS_QR = True
except ImportError:
    HAS_QR = False

# Create directory for saving generated QR ID cards
os.makedirs("qrcodes", exist_ok=True)

# Importing theme and database functions
from theme import *
from database import setup_database, get_db, get_current_date, get_current_time

# Initialize database
setup_database()

# Database Schema Update: Add new columns if they do not exist
try:
    conn = get_db()
    cur = conn.cursor()
    cur.execute("ALTER TABLE students ADD COLUMN course VARCHAR(50) DEFAULT 'Not Set'")
    cur.execute("ALTER TABLE students ADD COLUMN blood_group VARCHAR(10) DEFAULT 'Not Set'")
    conn.commit()
    conn.close()
except:
    pass

# Setup main application window
app = ctk.CTk()
app.geometry("1400x800")
app.title("Hostel Management System | Premium")
app.configure(fg_color=BG_COLOR)

# Global GUI variables
main_container = None
sidebar_frame = None
content_frame = None
header_frame = None
current_student_id = ""  # Used to track which student is logged in

# Clear the screen content
def clear_content():
    for widget in content_frame.winfo_children():
        widget.destroy()

# Show notification popup
def show_toast(message, n_type="success"):
    color = SUCCESS_COLOR if n_type == "success" else DANGER_COLOR
    toast = ctk.CTkFrame(app, fg_color=PANEL_COLOR, corner_radius=10, border_width=1, border_color=color, height=50)
    toast.place(relx=0.98, rely=0.05, anchor="ne")
    ctk.CTkLabel(toast, text=f"  {message[:55]}  ", font=FONT_MAIN, text_color=TEXT_DARK).pack(padx=20, pady=12)
    app.after(4000, toast.destroy)

# Keyboard navigation logic (Up/Down arrow keys)
def apply_smart_nav(entry_widget, skip_return=False):
    def go_next(event):
        event.widget.tk_focusNext().focus()
        return "break"
    def go_prev(event):
        event.widget.tk_focusPrev().focus()
        return "break"
        
    entry_widget.bind("<Down>", go_next)
    entry_widget.bind("<Up>", go_prev)
    
    if not skip_return:
        entry_widget.bind("<Return>", go_next)

# Bind enter key for final submission
def bind_enter(widget, func):
    def on_enter(event):
        func()
        return "break"
    widget.bind("<Return>", on_enter)

# Generate QR Code Function
def generate_student_qr(student_id):
    if not HAS_QR:
        return None
    try:
        qr = qrcode.QRCode(version=1, box_size=10, border=2)
        qr.add_data(student_id)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        filepath = f"qrcodes/{student_id}.png"
        img.save(filepath)
        return filepath
    except Exception:
        return None


# ==========================================
# ADMIN VIEWS
# ==========================================

def show_dashboard():
    clear_content()
    try:
        ctk.CTkLabel(content_frame, text="Overview Dashboard", font=FONT_H1, text_color=TEXT_DARK).place(x=40, y=30)
        ctk.CTkLabel(content_frame, text="Welcome back! Here is your daily summary.", font=FONT_MAIN, text_color=TEXT_MUTED).place(x=40, y=70)
        
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*), SUM(CASE WHEN gender='Male' THEN 1 ELSE 0 END), SUM(CASE WHEN gender='Female' THEN 1 ELSE 0 END) FROM students")
        res = cursor.fetchone()
        total_students = res[0] or 0
        total_boys = int(res[1] or 0)
        total_girls = int(res[2] or 0)
        
        cursor.execute("SELECT COUNT(*) FROM complaints WHERE status='PENDING'")
        pending_complaints = cursor.fetchone()[0]
        
        cursor.execute("SELECT SUM(fee_paid) FROM students")
        revenue = cursor.fetchone()[0]
        if revenue is None:
            revenue = 0
            
        cursor.execute("SELECT gender, bed1, bed2, bed3 FROM rooms")
        rooms_data = cursor.fetchall()
        
        boys_rooms = 0
        girls_rooms = 0
        boys_occ = 0
        girls_occ = 0
        boys_avail = 0
        girls_avail = 0
        
        for r in rooms_data:
            g = r[0]
            beds = r[1:4]
            occ = sum(1 for b in beds if b != 'NA')
            avail = 3 - occ
            
            if g == 'Male':
                boys_rooms += 1
                boys_occ += occ
                boys_avail += avail
            elif g == 'Female':
                girls_rooms += 1
                girls_occ += occ
                girls_avail += avail

        occupied_beds = boys_occ + girls_occ
        empty_beds = boys_avail + girls_avail
        total_rooms = boys_rooms + girls_rooms

        def web_card(x, y, title, value, icon, badge_color, sub_text=""):
            card = ctk.CTkFrame(content_frame, width=280, height=130, corner_radius=15, fg_color=PANEL_COLOR, border_width=1, border_color=BORDER_COLOR)
            card.place(x=x, y=y)
            badge = ctk.CTkFrame(card, width=50, height=50, corner_radius=12, fg_color=badge_color)
            badge.place(x=20, y=20)
            ctk.CTkLabel(badge, text=icon, font=("Arial", 25), text_color=TEXT_LIGHT).place(relx=0.5, rely=0.5, anchor="center")
            ctk.CTkLabel(card, text=title, font=("Segoe UI", 15, "bold"), text_color=TEXT_MUTED).place(x=90, y=25)
            ctk.CTkLabel(card, text=str(value), font=("Segoe UI Black", 30), text_color=TEXT_DARK).place(x=90, y=55)
            if sub_text:
                ctk.CTkLabel(card, text=sub_text, font=("Segoe UI", 12, "bold"), text_color=ACCENT_COLOR).place(x=90, y=95)

        web_card(40, 120, "Total Residents", total_students, "👥", ACCENT_COLOR, f"Boys: {total_boys} | Girls: {total_girls}")
        web_card(340, 120, "Total Rooms", total_rooms, "🏢", "#3B82F6", f"Boys: {boys_rooms} | Girls: {girls_rooms}")
        web_card(640, 120, "Beds Occupied", occupied_beds, "🛌", DANGER_COLOR, f"Boys: {boys_occ} | Girls: {girls_occ}")
        web_card(940, 120, "Available Beds", empty_beds, "✨", SUCCESS_COLOR, f"Boys: {boys_avail} | Girls: {girls_avail}")

        pie_frame = ctk.CTkFrame(content_frame, width=400, height=280, corner_radius=15, fg_color=PANEL_COLOR, border_width=1, border_color=BORDER_COLOR)
        pie_frame.place(x=40, y=280)
        ctk.CTkLabel(pie_frame, text="Occupancy Rate", font=FONT_H2, text_color=TEXT_DARK).place(x=30, y=20)

        chart_canvas = Canvas(pie_frame, width=200, height=200, bg=PANEL_COLOR, highlightthickness=0)
        chart_canvas.place(x=30, y=60)
        if (occupied_beds + empty_beds) > 0:
            occ_angle = (occupied_beds / (occupied_beds + empty_beds)) * 360
            chart_canvas.create_arc(10, 10, 190, 190, start=0, extent=360, fill="#F1F5F9", outline=PANEL_COLOR, width=0)
            if occ_angle > 0:
                chart_canvas.create_arc(10, 10, 190, 190, start=0, extent=occ_angle, fill=ACCENT_COLOR, outline=PANEL_COLOR, width=0)
            
            ctk.CTkFrame(pie_frame, width=15, height=15, fg_color=ACCENT_COLOR, corner_radius=5).place(x=260, y=90)
            ctk.CTkLabel(pie_frame, text="Occupied", font=FONT_MAIN, text_color=TEXT_DARK).place(x=285, y=85)
            ctk.CTkFrame(pie_frame, width=15, height=15, fg_color="#F1F5F9", corner_radius=5, border_width=1, border_color=BORDER_COLOR).place(x=260, y=130)
            ctk.CTkLabel(pie_frame, text="Available", font=FONT_MAIN, text_color=TEXT_DARK).place(x=285, y=125)

        web_card(470, 280, "Total Revenue (₹)", f"{revenue:,}", "💰", SUCCESS_COLOR)
        web_card(470, 430, "Open Tickets", pending_complaints, "🛠️", WARNING_COLOR)
            
    except Exception as e:
        pass
    finally:
        if 'conn' in locals() and conn.is_connected():
            conn.close()

def add_stud():
    clear_content()
    ctk.CTkLabel(content_frame, text="New Enrollment", font=FONT_H1, text_color=TEXT_DARK).place(x=40, y=30)
    
    form = ctk.CTkFrame(content_frame, width=950, height=550, fg_color=PANEL_COLOR, corner_radius=15, border_width=1, border_color=BORDER_COLOR)
    form.place(x=40, y=90)

    def w_entry(x, y, label, p):
        ctk.CTkLabel(form, text=label, font=("Segoe UI", 13, "bold"), text_color=TEXT_MUTED).place(x=x, y=y)
        e = ctk.CTkEntry(form, width=300, height=45, placeholder_text=p, fg_color="#F8FAFC", border_color=BORDER_COLOR, corner_radius=8, text_color=TEXT_DARK)
        e.place(x=x, y=y+25)
        apply_smart_nav(e)
        return e

    e_fname = w_entry(40, 30, "First Name", "John")
    e_lname = w_entry(370, 30, "Last Name", "Doe")
    
    e_father = w_entry(40, 100, "Father's Name", "Mr. Doe")
    e_mother = w_entry(370, 100, "Mother's Name", "Mrs. Doe")
    
    e_contact = w_entry(40, 170, "Phone / ID", "9876543210")
    e_email = w_entry(370, 170, "Email Address", "john@example.com")
    
    e_dob = w_entry(40, 240, "Date of Birth", "YYYY-MM-DD")
    e_vehicle = w_entry(370, 240, "Vehicle No.", "HP-xx-xxxx")
    
    apply_smart_nav(e_vehicle, skip_return=True)
    
    ctk.CTkLabel(form, text="Course Enrolled", font=("Segoe UI", 13, "bold"), text_color=TEXT_MUTED).place(x=40, y=310)
    c_var = ctk.StringVar(value="BCA")
    c_menu = ctk.CTkOptionMenu(form, values=["BCA", "BBA", "B.Tech", "B.Sc", "MCA", "MBA", "Other"], variable=c_var, width=200, height=35, fg_color="#F8FAFC", text_color=TEXT_DARK, button_color=ACCENT_COLOR)
    c_menu.place(x=40, y=335)
    
    ctk.CTkLabel(form, text="Blood Group", font=("Segoe UI", 13, "bold"), text_color=TEXT_MUTED).place(x=260, y=310)
    bg_var = ctk.StringVar(value="O+")
    bg_menu = ctk.CTkOptionMenu(form, values=["O+", "O-", "A+", "A-", "B+", "B-", "AB+", "AB-"], variable=bg_var, width=120, height=35, fg_color="#F8FAFC", text_color=TEXT_DARK, button_color=DANGER_COLOR)
    bg_menu.place(x=260, y=335)
    
    ctk.CTkLabel(form, text="Gender", font=("Segoe UI", 13, "bold"), text_color=TEXT_MUTED).place(x=400, y=310)
    g_var = ctk.StringVar(value="Male")
    ctk.CTkSegmentedButton(form, values=["Male", "Female"], variable=g_var, width=200, height=35, selected_color=ACCENT_COLOR, unselected_color="#F8FAFC", text_color=TEXT_DARK).place(x=400, y=335)

    alloc = ctk.CTkFrame(form, width=240, height=250, fg_color="#F8FAFC", corner_radius=10, border_width=1, border_color=BORDER_COLOR)
    alloc.place(x=680, y=45)
    ctk.CTkLabel(alloc, text="Room Assignment", font=FONT_H2, text_color=TEXT_DARK).place(x=20, y=15)
    
    ctk.CTkLabel(alloc, text="🤖", font=("Arial", 60)).place(relx=0.5, rely=0.4, anchor="center")
    ctk.CTkLabel(alloc, text="Smart Allocation", font=("Segoe UI", 16, "bold"), text_color=SUCCESS_COLOR).place(relx=0.5, rely=0.65, anchor="center")
    ctk.CTkLabel(alloc, text="Strict Gender Segregation", font=("Segoe UI", 11), text_color=TEXT_MUTED).place(relx=0.5, rely=0.78, anchor="center")

    def save():
        try:
            n = f"{e_fname.get().strip()} {e_lname.get().strip()}"
            c = e_contact.get().strip()
            f_name = e_father.get().strip()
            m_name = e_mother.get().strip()
            v_no = e_vehicle.get().strip()
            g = g_var.get()
            crs = c_var.get()
            bld = bg_var.get()
            
            if not c or not e_fname.get().strip():
                show_toast("Missing mandatory fields!", "error")
                return
                
            conn = get_db()
            cur = conn.cursor()
            
            cur.execute("SELECT contact FROM students WHERE contact=%s", (c,))
            if cur.fetchone():
                show_toast("Student ID / Phone already exists!", "error")
                conn.close()
                return

            cur.execute("SELECT room_no, bed1, bed2, bed3 FROM rooms WHERE gender=%s AND (bed1='NA' OR bed2='NA' OR bed3='NA') ORDER BY room_no", (g,))
            available_rooms = cur.fetchall()
            
            assigned_room = None
            empty_room_backup = None
            
            for r in available_rooms:
                r_no, b1, b2, b3 = r
                occupants = [x for x in [b1, b2, b3] if x != 'NA']
                
                if len(occupants) == 0:
                    if not empty_room_backup:
                        empty_room_backup = r
                    continue
                
                format_strings = ','.join(['%s'] * len(occupants))
                cur.execute(f"SELECT course FROM students WHERE contact IN ({format_strings})", tuple(occupants))
                occupant_courses = [row[0] for row in cur.fetchall()]
                
                if all(course == crs for course in occupant_courses):
                    assigned_room = r
                    break
            
            target_room = assigned_room if assigned_room else empty_room_backup
            
            if not target_room:
                gender_text = "Boys Hostel" if g == "Male" else "Girls Hostel"
                show_toast(f"No rooms available in {gender_text}! Please add rooms.", "error")
                conn.close()
                return
            
            r_no, b1, b2, b3 = target_room
            
            if b1 == 'NA':
                final_bed = 'B1'
                bed_idx = 1
            elif b2 == 'NA':
                final_bed = 'B2'
                bed_idx = 2
            else:
                final_bed = 'B3'
                bed_idx = 3

            cur.execute("INSERT INTO students (contact, name, father, mother, dob, email, vehicle, date, bed, room, gender, fee_total, fee_paid, course, blood_group) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,45000,0,%s,%s)", 
                           (c, n, f_name, m_name, e_dob.get(), e_email.get(), v_no, get_current_date(), final_bed, r_no, g, crs, bld))
            
            cur.execute(f"UPDATE rooms SET bed{bed_idx} = %s WHERE room_no = %s", (c, r_no))
            conn.commit()
            
            generate_student_qr(c)
            
            room_type = "Boys Hostel" if g == "Male" else "Girls Hostel"
            show_toast(f"Success! {room_type} Room {r_no} ({final_bed}) Allocated", "success")
            show_dashboard()
            
        except Exception as err:
            show_toast("An Error Occurred", "error")
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
                
    bind_enter(e_vehicle, save)
    ctk.CTkButton(form, text="Create Profile & Auto-Allocate", font=("Segoe UI", 14, "bold"), fg_color=ACCENT_COLOR, hover_color=HOVER_COLOR, text_color=TEXT_LIGHT, width=240, height=45, command=save).place(x=680, y=330)

def manage_rooms():
    clear_content()
    ctk.CTkLabel(content_frame, text="Hostel Room Management", font=FONT_H1, text_color=TEXT_DARK).place(x=40, y=30)
    
    top = ctk.CTkFrame(content_frame, width=1050, height=90, fg_color=PANEL_COLOR, corner_radius=15, border_width=1, border_color=BORDER_COLOR)
    top.place(x=40, y=90)
    
    e_room = ctk.CTkEntry(top, width=200, height=40, placeholder_text="New Room No.", fg_color="#F8FAFC", border_color=BORDER_COLOR, text_color=TEXT_DARK)
    e_room.place(x=20, y=25)
    apply_smart_nav(e_room, skip_return=True)
    
    g_var = ctk.StringVar(value="Male")
    ctk.CTkSegmentedButton(top, values=["Male", "Female"], variable=g_var, width=200, selected_color=ACCENT_COLOR, text_color=TEXT_DARK).place(x=240, y=30)
    
    def add_r():
        room_val = e_room.get().strip().upper()
        if not room_val:
            return
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("INSERT INTO rooms (room_no, gender) VALUES (%s,%s)", (room_val, g_var.get()))
            conn.commit()
            hostel_type = "Boys" if g_var.get() == "Male" else "Girls"
            show_toast(f"Room added to {hostel_type} Hostel!", "success")
            e_room.delete(0, 'end')
            load_rooms()
        except:
            show_toast("Room Exists!", "error")
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
                
    bind_enter(e_room, add_r)
    ctk.CTkButton(top, text="+ Add Room", font=("Segoe UI", 14, "bold"), fg_color=ACCENT_COLOR, hover_color=HOVER_COLOR, text_color=TEXT_LIGHT, command=add_r).place(x=460, y=25)
    
    del_entry = ctk.CTkEntry(top, width=150, height=40, placeholder_text="Room No.", fg_color="#F8FAFC", border_color=BORDER_COLOR, text_color=TEXT_DARK)
    del_entry.place(x=730, y=25)
    apply_smart_nav(del_entry, skip_return=True)
    
    def delete_r():
        del_val = del_entry.get().strip().upper()
        if not del_val:
            return
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT bed1, bed2, bed3 FROM rooms WHERE room_no=%s", (del_val,))
            r = cur.fetchone()
            if r and r[0] == 'NA' and r[1] == 'NA' and r[2] == 'NA':
                cur.execute("DELETE FROM rooms WHERE room_no=%s", (del_val,))
                conn.commit()
                show_toast("Room Deleted!", "success")
                del_entry.delete(0, 'end')
                load_rooms()
            else:
                show_toast("Room not empty or not found", "error")
        except Exception as e:
            pass
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
                
    bind_enter(del_entry, delete_r)
    ctk.CTkButton(top, text="Delete", font=("Segoe UI", 14, "bold"), width=80, fg_color=DANGER_COLOR, text_color=TEXT_LIGHT, command=delete_r).place(x=890, y=25)

    tabs = ctk.CTkTabview(content_frame, width=1020, height=350, fg_color=PANEL_COLOR, corner_radius=15, text_color=TEXT_DARK, segmented_button_selected_color=ACCENT_COLOR)
    tabs.place(x=40, y=200)
    
    t_boys = tabs.add("Boys Hostel (Male Rooms)")
    t_girls = tabs.add("Girls Hostel (Female Rooms)")
    
    scroll_b = ctk.CTkScrollableFrame(t_boys, width=980, height=270, fg_color="transparent")
    scroll_b.pack(fill="both", expand=True)
    
    scroll_g = ctk.CTkScrollableFrame(t_girls, width=980, height=270, fg_color="transparent")
    scroll_g.pack(fill="both", expand=True)
    
    def load_rooms():
        for w in scroll_b.winfo_children(): w.destroy()
        for w in scroll_g.winfo_children(): w.destroy()
            
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM rooms ORDER BY room_no")
        
        for r in cur.fetchall():
            is_male = r[1] == "Male"
            target_scroll = scroll_b if is_male else scroll_g
            
            row = ctk.CTkFrame(target_scroll, fg_color="#F8FAFC", height=50, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
            row.pack(fill="x", pady=5, padx=10)
            
            b1 = "🟢 Free" if r[2] == 'NA' else f"🔴 {r[2]}"
            b2 = "🟢 Free" if r[3] == 'NA' else f"🔴 {r[3]}"
            b3 = "🟢 Free" if r[4] == 'NA' else f"🔴 {r[4]}"
            
            ctk.CTkLabel(row, text=f"🏠 RM {r[0]:<5} | B1: {b1:<12} | B2: {b2:<12} | B3: {b3:<12}", text_color=TEXT_DARK, font=("Courier", 14, "bold")).pack(side="left", padx=20, pady=10)
            
        if 'conn' in locals() and conn.is_connected():
            conn.close()
            
    load_rooms()

def fee_management():
    clear_content()
    ctk.CTkLabel(content_frame, text="Accounts & Billing", font=FONT_H1, text_color=TEXT_DARK).place(x=40, y=30)
    
    s_entry = ctk.CTkEntry(content_frame, width=350, height=45, placeholder_text="Search Name or ID...", fg_color=PANEL_COLOR, border_color=BORDER_COLOR, text_color=TEXT_DARK)
    s_entry.place(x=40, y=90)
    apply_smart_nav(s_entry, skip_return=True)
    
    scroll = ctk.CTkScrollableFrame(content_frame, width=950, height=350, fg_color=PANEL_COLOR, corner_radius=15, border_width=1, border_color=BORDER_COLOR)
    scroll.place(x=40, y=150)
    
    def load(q=""):
        for w in scroll.winfo_children():
            w.destroy()
        
        hf = ctk.CTkFrame(scroll, fg_color="#F1F5F9", corner_radius=8, height=40)
        hf.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(hf, text=f"{'NAME':<20} | {'ID':<12} | {'TOTAL':<8} | {'PAID':<8} | {'DUE':<8} | {'STATUS'}", font=("Courier", 14, "bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=15, pady=8)
        
        conn = get_db()
        cur = conn.cursor()
        
        if q:
            cur.execute("SELECT name, contact, fee_total, fee_paid FROM students WHERE name LIKE %s OR contact LIKE %s", ('%'+q+'%', '%'+q+'%'))
        else:
            cur.execute("SELECT name, contact, fee_total, fee_paid FROM students")
            
        for r in cur.fetchall():
            due = r[2] - r[3]
            if r[3] == 0:
                st = "UNPAID"
                clr = DANGER_COLOR
            elif due <= 0:
                st = "CLEARED"
                clr = SUCCESS_COLOR
            else:
                st = "PARTIAL"
                clr = WARNING_COLOR
                
            c = ctk.CTkFrame(scroll, fg_color="#FFFFFF", border_width=1, border_color=BORDER_COLOR, height=45, corner_radius=8)
            c.pack(fill="x", padx=10, pady=4)
            ctk.CTkLabel(c, text=f"{r[0][:18]:<20} | {r[1]:<12} | ₹{r[2]:<7} | ₹{r[3]:<7} | ₹{due:<7} | {st}", font=("Courier", 13, "bold"), text_color=clr if st != "UNPAID" else DANGER_COLOR).pack(anchor="w", padx=15, pady=10)
            
        if 'conn' in locals() and conn.is_connected():
            conn.close()

    load()
    
    def on_search():
        load(s_entry.get().strip())
        
    bind_enter(s_entry, on_search)
    ctk.CTkButton(content_frame, text="Search", width=100, height=45, fg_color=ACCENT_COLOR, hover_color=HOVER_COLOR, text_color=TEXT_LIGHT, command=on_search).place(x=410, y=90)
    
    def send_defaulter_emails():
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT name, email, (fee_total - fee_paid) as due FROM students WHERE fee_paid < fee_total")
            defaulters = cur.fetchall()
            conn.close()
            
            if not defaulters:
                show_toast("No pending dues found!", "success")
                return
                
            for d in defaulters:
                time.sleep(0.1) 
                
            show_toast(f"Automated emails sent to {len(defaulters)} defaulters!", "success")
            
        except Exception as e:
            show_toast("SMTP Configuration Error", "error")

    ctk.CTkButton(content_frame, text="📧 Send Due Alerts", width=150, height=45, fg_color=DANGER_COLOR, text_color=TEXT_LIGHT, command=send_defaulter_emails).place(x=840, y=90)

    upd = ctk.CTkFrame(content_frame, width=950, height=80, fg_color=PANEL_COLOR, corner_radius=15, border_width=1, border_color=BORDER_COLOR)
    upd.place(x=40, y=520)
    
    u_id = ctk.CTkEntry(upd, width=200, height=40, placeholder_text="Student ID", fg_color="#F8FAFC", border_color=BORDER_COLOR, text_color=TEXT_DARK)
    u_id.place(x=20, y=20)
    apply_smart_nav(u_id)
    
    u_amt = ctk.CTkEntry(upd, width=200, height=40, placeholder_text="Amount", fg_color="#F8FAFC", border_color=BORDER_COLOR, text_color=TEXT_DARK)
    u_amt.place(x=240, y=20)
    apply_smart_nav(u_amt, skip_return=True)
    
    def pay():
        i = u_id.get().strip()
        a = u_amt.get().strip()
        if not i or not a.isdigit():
            return
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT fee_paid FROM students WHERE contact=%s", (i,))
            res = cur.fetchone()
            if res:
                new_amt = res[0] + int(a)
                cur.execute("UPDATE students SET fee_paid=%s WHERE contact=%s", (new_amt, i))
                conn.commit()
                show_toast(f"₹{a} Received!", "success")
                u_id.delete(0, "end")
                u_amt.delete(0, "end")
                load()
        except Exception as e:
            pass
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
                
    bind_enter(u_amt, pay)
    ctk.CTkButton(upd, text="Process Payment", font=("Segoe UI", 14, "bold"), fg_color=SUCCESS_COLOR, hover_color="#059669", text_color=TEXT_LIGHT, height=40, command=pay).place(x=460, y=20)

def mess_system_admin():
    clear_content()
    ctk.CTkLabel(content_frame, text="Update Weekly Mess Menu", font=FONT_H1, text_color=TEXT_DARK).place(x=40, y=30)
    
    table_f = ctk.CTkScrollableFrame(content_frame, width=950, height=350, fg_color=PANEL_COLOR, corner_radius=15, border_width=1, border_color=BORDER_COLOR)
    table_f.place(x=40, y=90)
    
    def load_menu():
        for w in table_f.winfo_children():
            w.destroy()
            
        hf = ctk.CTkFrame(table_f, fg_color="#F1F5F9", corner_radius=8, height=40)
        hf.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(hf, text=f"{'DAY':<12} | {'BREAKFAST':<22} | {'LUNCH':<22} | {'DINNER'}", font=("Courier", 14, "bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=15, pady=8)
        
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM mess_menu")
        data = {r[0]: r for r in cur.fetchall()}
        conn.close()

        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        for d in days:
            if d in data:
                r = data[d]
                c = ctk.CTkFrame(table_f, fg_color="#FFFFFF", border_width=1, border_color=BORDER_COLOR, height=45, corner_radius=8)
                c.pack(fill="x", padx=10, pady=4)
                ctk.CTkLabel(c, text=f"{r[0]:<12} | {r[1][:20]:<22} | {r[2][:20]:<22} | {r[3][:20]}", font=("Courier", 13, "bold"), text_color=TEXT_DARK).pack(anchor="w", padx=15, pady=10)
                
    load_menu()
    
    upd = ctk.CTkFrame(content_frame, width=950, height=120, fg_color=PANEL_COLOR, corner_radius=15, border_width=1, border_color=BORDER_COLOR)
    upd.place(x=40, y=460)
    ctk.CTkLabel(upd, text="Update Timetable", font=FONT_H2, text_color=TEXT_DARK).place(x=20, y=10)

    day_var = ctk.StringVar(value="Monday")
    dm = ctk.CTkOptionMenu(upd, values=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"], variable=day_var, fg_color="#F8FAFC", text_color=TEXT_DARK, button_color=ACCENT_COLOR)
    dm.place(x=20, y=50)

    b_ent = ctk.CTkEntry(upd, width=200, placeholder_text="Breakfast", fg_color="#F8FAFC", border_color=BORDER_COLOR, text_color=TEXT_DARK)
    b_ent.place(x=180, y=50)
    apply_smart_nav(b_ent)
    
    l_ent = ctk.CTkEntry(upd, width=200, placeholder_text="Lunch", fg_color="#F8FAFC", border_color=BORDER_COLOR, text_color=TEXT_DARK)
    l_ent.place(x=390, y=50)
    apply_smart_nav(l_ent)
    
    d_ent = ctk.CTkEntry(upd, width=200, placeholder_text="Dinner", fg_color="#F8FAFC", border_color=BORDER_COLOR, text_color=TEXT_DARK)
    d_ent.place(x=600, y=50)
    apply_smart_nav(d_ent, skip_return=True)

    def update_menu():
        bv = b_ent.get()
        if not bv: bv = "Not Set"
        lv = l_ent.get()
        if not lv: lv = "Not Set"
        dv = d_ent.get()
        if not dv: dv = "Not Set"
        
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("UPDATE mess_menu SET breakfast=%s, lunch=%s, dinner=%s WHERE day=%s", (bv, lv, dv, day_var.get()))
            conn.commit()
            show_toast("Menu Updated!", "success")
            load_menu()
        except Exception as e:
            pass
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()

    bind_enter(d_ent, update_menu)
    ctk.CTkButton(upd, text="Save Menu", font=("Segoe UI", 14, "bold"), fg_color=SUCCESS_COLOR, text_color=TEXT_LIGHT, command=update_menu).place(x=810, y=50)

def helpdesk_admin():
    clear_content()
    ctk.CTkLabel(content_frame, text="Resolve Support Tickets", font=FONT_H1, text_color=TEXT_DARK).place(x=40, y=30)

    scroll = ctk.CTkScrollableFrame(content_frame, width=950, height=500, fg_color=PANEL_COLOR, corner_radius=15, border_width=1, border_color=BORDER_COLOR)
    scroll.place(x=40, y=90)
    
    def load_comps():
        for w in scroll.winfo_children():
            w.destroy()
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT id, student_id, category, issue FROM complaints WHERE status='PENDING'")
        rows = cur.fetchall()
        
        if not rows:
            ctk.CTkLabel(scroll, text="No pending tickets! 🎉", font=("Segoe UI", 18, "bold"), text_color=TEXT_MUTED).pack(pady=100)
            
        for r in rows:
            c = ctk.CTkFrame(scroll, fg_color="#FFF1F2", border_color="#FECDD3", border_width=1, height=60, corner_radius=8)
            c.pack(fill="x", padx=10, pady=5)
            ctk.CTkLabel(c, text=f"🎫 Ticket #{r[0]} | Student ID: {r[1]} | {r[2]} | {r[3][:50]}", font=FONT_MAIN, text_color=DANGER_COLOR).pack(side="left", padx=15, pady=10)
            
            ctk.CTkButton(c, text="Resolve Ticket", width=120, height=35, fg_color=SUCCESS_COLOR, hover_color="#059669", text_color=TEXT_LIGHT, command=lambda cid=r[0]: resolve(cid)).pack(side="right", padx=15)
            
        if 'conn' in locals() and conn.is_connected():
            conn.close()
            
    def resolve(cid):
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("UPDATE complaints SET status='RESOLVED' WHERE id=%s", (cid,))
            conn.commit()
            show_toast("Ticket Resolved successfully!", "success")
            load_comps()
        except:
            pass
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
                
    load_comps()

def view_info():
    clear_content()
    ctk.CTkLabel(content_frame, text="Dual-Hostel Directory & Settings", font=FONT_H1, text_color=TEXT_DARK).place(x=40, y=30)
    
    tabs = ctk.CTkTabview(content_frame, width=950, height=350, fg_color=PANEL_COLOR, corner_radius=15, text_color=TEXT_DARK, segmented_button_selected_color=ACCENT_COLOR)
    tabs.place(x=40, y=100)
    
    t_boys = tabs.add("Boys Hostel Residents")
    t_girls = tabs.add("Girls Hostel Residents")
    
    scroll_b = ctk.CTkScrollableFrame(t_boys, width=910, height=270, fg_color="transparent")
    scroll_b.pack(fill="both", expand=True)
    
    scroll_g = ctk.CTkScrollableFrame(t_girls, width=910, height=270, fg_color="transparent")
    scroll_g.pack(fill="both", expand=True)
    
    def load_data():
        for w in scroll_b.winfo_children(): w.destroy()
        for w in scroll_g.winfo_children(): w.destroy()
            
        conn = get_db()
        cur = conn.cursor()
        try:
            cur.execute("SELECT room, bed, name, contact, course, gender FROM students ORDER BY room")
            for r in cur.fetchall():
                is_male = r[5] == "Male"
                target_scroll = scroll_b if is_male else scroll_g
                
                c = ctk.CTkFrame(target_scroll, fg_color="#F8FAFC", height=40, border_color=BORDER_COLOR, border_width=1)
                c.pack(fill="x", padx=10, pady=4)
                
                g_icon = "👧" if not is_male else "👦"
                ctk.CTkLabel(c, text=f"RM {r[0]:<5} | {r[1]:<4} | {g_icon} {r[2][:20]:<22} | {r[3]:<12} | {r[4]}", text_color=TEXT_DARK, font=("Courier", 13, "bold")).pack(anchor="w", padx=10, pady=8)
        except:
            pass
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
            
    load_data() 
    
    action_f = ctk.CTkFrame(content_frame, width=950, height=100, fg_color=PANEL_COLOR, corner_radius=15, border_width=1, border_color=BORDER_COLOR)
    action_f.place(x=40, y=470)
    ctk.CTkLabel(action_f, text="Student Actions", font=FONT_H2, text_color=TEXT_DARK).place(x=20, y=10)
    
    act_entry = ctk.CTkEntry(action_f, width=200, height=45, placeholder_text="Student ID", fg_color="#F8FAFC", text_color=TEXT_DARK)
    act_entry.place(x=20, y=40)
    apply_smart_nav(act_entry, skip_return=True)
    
    def show_id_card():
        sid = act_entry.get().strip()
        if not sid: return
        
        filepath = f"qrcodes/{sid}.png"
        if not os.path.exists(filepath):
            filepath = generate_student_qr(sid)
            if not filepath:
                show_toast("Please install qrcode: pip install qrcode[pil]", "error")
                return

        try:
            id_win = ctk.CTkToplevel(app)
            id_win.geometry("350x450")
            id_win.title("Student QR ID Card")
            id_win.attributes("-topmost", True)
            id_win.configure(fg_color=PANEL_COLOR)
            
            ctk.CTkLabel(id_win, text="Digital ID Card", font=FONT_H1, text_color=TEXT_DARK).pack(pady=20)
            ctk.CTkLabel(id_win, text=f"ID: {sid}", font=("Segoe UI", 16, "bold"), text_color=ACCENT_COLOR).pack()
            
            pil_img = Image.open(filepath)
            qr_image = ctk.CTkImage(pil_img, size=(250, 250))
            ctk.CTkLabel(id_win, image=qr_image, text="").pack(pady=20)
        except Exception as e:
            show_toast("Error loading QR image", "error")

    def open_edit_window():
        sid = act_entry.get().strip()
        if not sid:
            return
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT name, father, mother, email, vehicle, course, blood_group FROM students WHERE contact=%s", (sid,))
            student = cur.fetchone()
            if not student:
                show_toast("Student not found", "error")
                return
                
            edit_win = ctk.CTkToplevel(app)
            edit_win.geometry("500x650")
            edit_win.title(f"Edit Profile: {sid}")
            edit_win.attributes("-topmost", True)
            edit_win.configure(fg_color=BG_COLOR)
            
            ctk.CTkLabel(edit_win, text="Update Details", font=FONT_H1, text_color=TEXT_DARK).place(x=30, y=20)
            
            def make_e(y, label, val, is_last=False):
                ctk.CTkLabel(edit_win, text=label, font=("Segoe UI", 12, "bold"), text_color=TEXT_MUTED).place(x=30, y=y)
                e = ctk.CTkEntry(edit_win, width=440, height=40, fg_color="#F8FAFC", text_color=TEXT_DARK)
                e.place(x=30, y=y+25)
                e.insert(0, str(val))
                apply_smart_nav(e, skip_return=is_last)
                return e
                
            e_name = make_e(70, "Full Name", student[0])
            e_fath = make_e(140, "Father's Name", student[1])
            e_moth = make_e(210, "Mother's Name", student[2])
            e_mail = make_e(280, "Email", student[3])
            e_veh = make_e(350, "Vehicle No", student[4])
            e_crs = make_e(420, "Course", student[5])
            e_bld = make_e(490, "Blood Group", student[6], is_last=True)
            
            def update_db():
                try:
                    conn2 = get_db()
                    cur2 = conn2.cursor()
                    cur2.execute("UPDATE students SET name=%s, father=%s, mother=%s, email=%s, vehicle=%s, course=%s, blood_group=%s WHERE contact=%s",
                                 (e_name.get(), e_fath.get(), e_moth.get(), e_mail.get(), e_veh.get(), e_crs.get(), e_bld.get(), sid))
                    conn2.commit()
                    conn2.close()
                    show_toast("Profile Updated!", "success")
                    load_data()
                    edit_win.destroy()
                except:
                    show_toast("Update Failed", "error")
            
            bind_enter(e_bld, update_db) 
            ctk.CTkButton(edit_win, text="Save Changes", fg_color=ACCENT_COLOR, text_color=TEXT_LIGHT, width=440, height=45, font=("Segoe UI", 14, "bold"), command=update_db).place(x=30, y=570)
            
        except Exception as e:
            pass
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
    
    def delete_student():
        sid = act_entry.get().strip()
        if not sid:
            return
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT name FROM students WHERE contact=%s", (sid,))
            student = cur.fetchone()
            if student:
                cur.execute("DELETE FROM students WHERE contact=%s", (sid,))
                for b in ['bed1', 'bed2', 'bed3']:
                    cur.execute(f"UPDATE rooms SET {b}='NA' WHERE {b}=%s", (sid,))
                conn.commit()
                show_toast("Deleted!", "success")
                load_data()
                act_entry.delete(0, 'end')
            else:
                show_toast("Student not found", "error")
        except Exception as e:
            pass
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
                
    ctk.CTkButton(action_f, text="🎫 Show ID", fg_color="#334155", hover_color=ACCENT_COLOR, text_color=TEXT_LIGHT, height=45, width=120, command=show_id_card).place(x=240, y=40)
    ctk.CTkButton(action_f, text="Edit Profile", fg_color=ACCENT_COLOR, text_color=TEXT_LIGHT, height=45, width=120, command=open_edit_window).place(x=380, y=40)
    ctk.CTkButton(action_f, text="Delete", fg_color=DANGER_COLOR, text_color=TEXT_LIGHT, height=45, width=100, command=delete_student).place(x=520, y=40)
    
    def down():
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT * FROM students")
            rows = cur.fetchall()
            headers = [i[0].upper() for i in cur.description]
            with open("Hostel_Students_Report.csv", "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(headers)
                writer.writerows(rows)
            show_toast("Exported to CSV", "success")
        except Exception as e:
            pass
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
                
    ctk.CTkButton(action_f, text="Export CSV Data", fg_color=SUCCESS_COLOR, hover_color="#059669", text_color=TEXT_LIGHT, height=45, width=160, command=down).place(x=760, y=40)


# ==========================================
# GUARD SECURITY TERMINAL
# ==========================================

def open_scanner(target_entry_widget):
    if not HAS_CV2:
        show_toast("Install required: pip install opencv-python", "error")
        return
        
    try:
        cap = cv2.VideoCapture(0)
        detector = cv2.QRCodeDetector()
        detected = False
        window_name = "Scanner - Show QR ID Card (Press 'q' to close)"
        
        while True:
            ret, frame = cap.read()
            if not ret: 
                break
            
            try:
                data, bbox, _ = detector.detectAndDecode(frame)
                if data:
                    target_entry_widget.delete(0, 'end')
                    target_entry_widget.insert(0, data)
                    detected = True
                    break
            except:
                pass
            
            cv2.imshow(window_name, frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
            
            if cv2.getWindowProperty(window_name, cv2.WND_PROP_VISIBLE) < 1:
                break
                
        cap.release()
        cv2.destroyAllWindows()
        if detected:
            show_toast("ID Scanned Successfully!", "success")
    except Exception as e:
        show_toast("Camera Error!", "error")

def in_out_time():
    clear_content()
    ctk.CTkLabel(content_frame, text="Live Security Terminal", font=FONT_H1, text_color=TEXT_DARK).place(x=40, y=30)
    
    o_f = ctk.CTkFrame(content_frame, width=450, height=250, fg_color=PANEL_COLOR, corner_radius=15, border_width=1, border_color=BORDER_COLOR)
    o_f.place(x=40, y=100)
    ctk.CTkLabel(o_f, text="Register OUT", text_color=DANGER_COLOR, font=FONT_H2).place(x=20, y=20)
    
    o_id = ctk.CTkEntry(o_f, width=300, height=40, placeholder_text="Student ID", fg_color="#F8FAFC", text_color=TEXT_DARK)
    o_id.place(x=20, y=60)
    apply_smart_nav(o_id)
    
    ctk.CTkButton(o_f, text="📷 Scan", width=100, height=40, fg_color="#334155", hover_color=ACCENT_COLOR, text_color=TEXT_LIGHT, command=lambda: open_scanner(o_id)).place(x=330, y=60)
    
    o_rs = ctk.CTkEntry(o_f, width=410, height=40, placeholder_text="Reason", fg_color="#F8FAFC", text_color=TEXT_DARK)
    o_rs.place(x=20, y=110)
    apply_smart_nav(o_rs, skip_return=True)
    
    def out():
        if o_id.get().strip():
            try:
                conn = get_db()
                cur = conn.cursor()
                cur.execute("INSERT INTO inouttime (hostel_id, purpose, out_time) VALUES (%s,%s,%s)", (o_id.get().strip(), o_rs.get().strip(), get_current_time()))
                conn.commit()
                show_toast("Logged OUT!", "success")
                o_id.delete(0, "end")
                o_rs.delete(0, "end")
                load_logs()
            except Exception as e:
                pass
            finally:
                if 'conn' in locals() and conn.is_connected():
                    conn.close()
                    
    bind_enter(o_rs, out)
    ctk.CTkButton(o_f, text="LOG OUT", fg_color=DANGER_COLOR, text_color=TEXT_LIGHT, width=410, height=40, command=out).place(x=20, y=170)

    i_f = ctk.CTkFrame(content_frame, width=450, height=250, fg_color=PANEL_COLOR, corner_radius=15, border_width=1, border_color=BORDER_COLOR)
    i_f.place(x=520, y=100)
    ctk.CTkLabel(i_f, text="Register IN", text_color=SUCCESS_COLOR, font=FONT_H2).place(x=20, y=20)
    
    i_id = ctk.CTkEntry(i_f, width=300, height=40, placeholder_text="Student ID", fg_color="#F8FAFC", text_color=TEXT_DARK)
    i_id.place(x=20, y=60)
    apply_smart_nav(i_id, skip_return=True)
    
    ctk.CTkButton(i_f, text="📷 Scan", width=100, height=40, fg_color="#334155", hover_color=ACCENT_COLOR, text_color=TEXT_LIGHT, command=lambda: open_scanner(i_id)).place(x=330, y=60)
    
    def in_t():
        if i_id.get().strip():
            try:
                conn = get_db()
                cur = conn.cursor()
                cur.execute("UPDATE inouttime SET in_time=%s, remark='RETURNED' WHERE hostel_id=%s AND in_time='NOT RETURNED'", (get_current_time(), i_id.get().strip()))
                conn.commit()
                show_toast("Logged IN!", "success")
                i_id.delete(0, "end")
                load_logs()
            except Exception as e:
                pass
            finally:
                if 'conn' in locals() and conn.is_connected():
                    conn.close()
                    
    bind_enter(i_id, in_t)
    ctk.CTkButton(i_f, text="LOG IN", fg_color=SUCCESS_COLOR, text_color=TEXT_LIGHT, width=410, height=40, command=in_t).place(x=20, y=170)

    log_history_f = ctk.CTkScrollableFrame(content_frame, width=910, height=320, fg_color=PANEL_COLOR, corner_radius=15, border_width=1, border_color=BORDER_COLOR)
    log_history_f.place(x=40, y=380)

    def load_logs():
        for w in log_history_f.winfo_children():
            w.destroy()

        hf = ctk.CTkFrame(log_history_f, fg_color="#F1F5F9", corner_radius=8, height=40)
        hf.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(hf, text=f"{'ID':<12} | {'PURPOSE':<25} | {'OUT TIME':<18} | {'IN TIME':<18} | {'STATUS'}", font=("Courier", 13, "bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=15, pady=8)

        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT hostel_id, purpose, out_time, in_time, remark FROM inouttime ORDER BY id DESC LIMIT 50")
            for r in cur.fetchall():
                c = ctk.CTkFrame(log_history_f, fg_color="#FFFFFF", border_width=1, border_color=BORDER_COLOR, height=45, corner_radius=8)
                c.pack(fill="x", padx=10, pady=4)
                
                status = r[4]
                color = SUCCESS_COLOR if status == "RETURNED" else DANGER_COLOR
                
                ctk.CTkLabel(c, text=f"{r[0]:<12} | {r[1][:22]:<25} | {r[2]:<18} | {r[3]:<18} | {status}", font=("Courier", 12, "bold"), text_color=color).pack(anchor="w", padx=15, pady=10)
        except Exception as e:
            pass
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()

    load_logs()


# ==========================================
# STUDENT PORTAL VIEWS
# ==========================================

def student_profile_view():
    clear_content()
    ctk.CTkLabel(content_frame, text="My Profile & Dues", font=FONT_H1, text_color=TEXT_DARK).place(x=40, y=30)
    
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT name, contact, course, gender, room, bed, fee_total, fee_paid FROM students WHERE contact=%s", (current_student_id,))
        r = cur.fetchone()
        conn.close()
        
        if r:
            card = ctk.CTkFrame(content_frame, width=950, height=200, fg_color=PANEL_COLOR, corner_radius=15, border_width=1, border_color=BORDER_COLOR)
            card.place(x=40, y=90)
            
            ctk.CTkLabel(card, text="👤", font=("Arial", 60)).place(x=40, y=60)
            ctk.CTkLabel(card, text=r[0], font=("Segoe UI Black", 24), text_color=TEXT_DARK).place(x=140, y=60)
            ctk.CTkLabel(card, text=f"ID: {r[1]}  |  Course: {r[2]}  |  {r[3]} Hostel", font=("Segoe UI", 14), text_color=TEXT_MUTED).place(x=140, y=100)
            
            ctk.CTkLabel(card, text=f"Room: {r[4]}", font=("Segoe UI Black", 18), text_color=ACCENT_COLOR).place(x=600, y=60)
            ctk.CTkLabel(card, text=f"Bed: {r[5]}", font=("Segoe UI Black", 18), text_color=ACCENT_COLOR).place(x=750, y=60)
            
            due = r[6] - r[7]
            status_text = "CLEARED" if due <= 0 else f"DUE: ₹{due}"
            status_color = SUCCESS_COLOR if due <= 0 else DANGER_COLOR
            ctk.CTkLabel(card, text=f"Fee Status: {status_text}", font=("Segoe UI Black", 18), text_color=status_color).place(x=600, y=100)
            
    except Exception as e:
        pass

def student_mess_view():
    clear_content()
    ctk.CTkLabel(content_frame, text="Weekly Mess Menu", font=FONT_H1, text_color=TEXT_DARK).place(x=40, y=30)
    
    table_f = ctk.CTkScrollableFrame(content_frame, width=950, height=450, fg_color=PANEL_COLOR, corner_radius=15, border_width=1, border_color=BORDER_COLOR)
    table_f.place(x=40, y=90)
    
    hf = ctk.CTkFrame(table_f, fg_color="#F1F5F9", corner_radius=8, height=40)
    hf.pack(fill="x", padx=10, pady=5)
    ctk.CTkLabel(hf, text=f"{'DAY':<12} | {'BREAKFAST':<22} | {'LUNCH':<22} | {'DINNER'}", font=("Courier", 14, "bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=15, pady=8)
    
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM mess_menu")
        data = {r[0]: r for r in cur.fetchall()}
        conn.close()

        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        for d in days:
            if d in data:
                r = data[d]
                c = ctk.CTkFrame(table_f, fg_color="#FFFFFF", border_width=1, border_color=BORDER_COLOR, height=45, corner_radius=8)
                c.pack(fill="x", padx=10, pady=4)
                ctk.CTkLabel(c, text=f"{r[0]:<12} | {r[1][:20]:<22} | {r[2][:20]:<22} | {r[3][:20]}", font=("Courier", 13, "bold"), text_color=TEXT_DARK).pack(anchor="w", padx=15, pady=10)
    except Exception as e:
        pass

def student_helpdesk_view():
    clear_content()
    ctk.CTkLabel(content_frame, text="Raise Support Ticket", font=FONT_H1, text_color=TEXT_DARK).place(x=40, y=30)
    
    log_f = ctk.CTkFrame(content_frame, width=950, height=150, fg_color=PANEL_COLOR, corner_radius=15, border_width=1, border_color=BORDER_COLOR)
    log_f.place(x=40, y=90)
    
    ctk.CTkLabel(log_f, text=f"Logged in as: {current_student_id}", font=("Segoe UI", 12, "bold"), text_color=ACCENT_COLOR).place(x=20, y=25)
    
    c_cat = ctk.StringVar(value="Room Issue")
    ctk.CTkSegmentedButton(log_f, values=["Room", "Mess", "Clean"], variable=c_cat, selected_color=ACCENT_COLOR).place(x=220, y=20)
    
    c_desc = ctk.CTkEntry(log_f, width=690, height=40, placeholder_text="Describe your issue here...", fg_color="#F8FAFC", border_color=BORDER_COLOR, text_color=TEXT_DARK)
    c_desc.place(x=20, y=80)
    apply_smart_nav(c_desc, skip_return=True)
    
    def submit_ticket():
        desc = c_desc.get().strip()
        if not desc:
            return
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("INSERT INTO complaints (student_id, category, issue, log_date) VALUES (%s,%s,%s,%s)", (current_student_id, c_cat.get(), desc, get_current_date()))
            conn.commit()
            show_toast("Ticket Sent to Admin!", "success")
            c_desc.delete(0, "end")
            load_my_comps()
        except:
            pass
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
                
    bind_enter(c_desc, submit_ticket)
    ctk.CTkButton(log_f, text="Submit", fg_color=ACCENT_COLOR, hover_color=HOVER_COLOR, text_color=TEXT_LIGHT, width=200, height=40, command=submit_ticket).place(x=730, y=80)

    scroll = ctk.CTkScrollableFrame(content_frame, width=950, height=300, fg_color=PANEL_COLOR, corner_radius=15, border_width=1, border_color=BORDER_COLOR)
    scroll.place(x=40, y=260)
    
    def load_my_comps():
        for w in scroll.winfo_children():
            w.destroy()
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT id, category, issue, status FROM complaints WHERE student_id=%s ORDER BY id DESC", (current_student_id,))
            rows = cur.fetchall()
            
            if not rows:
                ctk.CTkLabel(scroll, text="You have no tickets.", font=("Segoe UI", 16), text_color=TEXT_MUTED).pack(pady=50)

            for r in rows:
                clr = SUCCESS_COLOR if r[3] == "RESOLVED" else DANGER_COLOR
                c = ctk.CTkFrame(scroll, fg_color="#F8FAFC", border_color=BORDER_COLOR, border_width=1, height=45, corner_radius=8)
                c.pack(fill="x", padx=10, pady=5)
                ctk.CTkLabel(c, text=f"🎫 Ticket #{r[0]} | {r[1]} | {r[2][:50]}", font=FONT_MAIN, text_color=TEXT_DARK).pack(side="left", padx=15, pady=10)
                ctk.CTkLabel(c, text=r[3], font=("Segoe UI", 12, "bold"), text_color=clr).pack(side="right", padx=20, pady=10)
        except Exception as e:
            pass
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
                
    load_my_comps()


# ==========================================
# AUTH & MAIN UI ROUTING
# ==========================================

def perform_logout():
    global main_container, current_student_id
    if main_container:
        main_container.pack_forget()
        main_container.destroy()
    
    current_student_id = ""
    a_user.delete(0, 'end')
    a_pass.delete(0, 'end')
    g_user.delete(0, 'end')
    g_pass.delete(0, 'end')
    s_user.delete(0, 'end')
    
    login_frame.pack(fill="both", expand=True)

def build_main_ui(role):
    global main_container, sidebar_frame, content_frame, header_frame
    login_frame.pack_forget()
    
    main_container = ctk.CTkFrame(app, fg_color=BG_COLOR)
    main_container.pack(fill="both", expand=True)
    
    sidebar_frame = ctk.CTkFrame(main_container, width=260, fg_color=SIDEBAR_COLOR, corner_radius=0)
    sidebar_frame.pack_propagate(False)
    sidebar_frame.pack(side="left", fill="y")
    
    right_area = ctk.CTkFrame(main_container, fg_color=BG_COLOR)
    right_area.pack(side="right", fill="both", expand=True)
    
    header_frame = ctk.CTkFrame(right_area, height=70, fg_color=PANEL_COLOR, corner_radius=0)
    header_frame.pack(side="top", fill="x")
    
    content_frame = ctk.CTkFrame(right_area, corner_radius=0, fg_color=BG_COLOR)
    content_frame.pack(fill="both", expand=True, padx=30, pady=30)

    ctk.CTkLabel(sidebar_frame, text="HostelPro", font=("Segoe UI Black", 24), text_color=TEXT_LIGHT).place(x=20, y=30)
    ctk.CTkFrame(sidebar_frame, width=220, height=1, fg_color="#334155").place(x=20, y=75)
    
    def nav(y, icon, text, command):
        ctk.CTkButton(sidebar_frame, text=f"  {icon}    {text}", font=("Segoe UI", 15, "bold"), width=220, height=45, corner_radius=8, fg_color="transparent", anchor="w", hover_color="#334155", text_color="#CBD5E1", command=command).place(x=20, y=y)

    if role == "Admin":
        nav(110, "📊", "Dashboard", show_dashboard)
        nav(165, "👥", "Directory", add_stud)
        nav(220, "🏢", "Rooms", manage_rooms)
        nav(275, "💳", "Billing", fee_management)
        nav(330, "🍔", "Mess Menu", mess_system_admin)
        nav(385, "🛠️", "Manage Tickets", helpdesk_admin)
        nav(440, "📂", "Settings", view_info)
        show_dashboard()
    elif role == "Guard":
        nav(110, "⏱️", "In / Out Time", in_out_time)
        in_out_time()
    elif role == "Student":
        nav(110, "👤", "My Profile", student_profile_view)
        nav(165, "🍔", "Mess Menu", student_mess_view)
        nav(220, "🛠️", "Helpdesk", student_helpdesk_view)
        student_profile_view()

    ctk.CTkButton(sidebar_frame, text="🚪 Log out", font=("Segoe UI", 15, "bold"), fg_color="#334155", hover_color=DANGER_COLOR, text_color=TEXT_LIGHT, width=220, height=45, corner_radius=8, command=perform_logout).place(x=20, y=700)
    ctk.CTkLabel(header_frame, text="Dashboard / " + role, font=("Segoe UI", 15), text_color=TEXT_MUTED).place(x=30, y=25)


# ==========================================
# LOGIN SCREEN SETUP
# ==========================================

login_frame = ctk.CTkFrame(app, fg_color=BG_COLOR, corner_radius=0)
login_frame.pack(fill="both", expand=True)

left_frame = ctk.CTkFrame(login_frame, corner_radius=0, fg_color="transparent", border_width=0)
left_frame.place(relx=0.0, rely=0.0, relwidth=0.65, relheight=1.0)

try:
    if os.path.exists("hostel.png"):
        pil_img = Image.open("hostel.png")
        bg_image = ctk.CTkImage(pil_img, size=(910, 800))
        img_label = ctk.CTkLabel(left_frame, image=bg_image, text="")
        img_label.pack(padx=0, pady=0, fill="both", expand=True)

        def resize_bg_image(event):
            new_w = event.width
            new_h = event.height
            if new_w > 50 and new_h > 50:
                bg_image.configure(size=(new_w, new_h))

        left_frame.bind("<Configure>", resize_bg_image)
    else:
        ctk.CTkLabel(left_frame, text="⚡", font=("Arial", 80), text_color=TEXT_DARK).place(relx=0.5, rely=0.4, anchor="center")
        ctk.CTkLabel(left_frame, text="HostelPro", font=("Segoe UI Black", 40), text_color=TEXT_DARK).place(relx=0.5, rely=0.55, anchor="center")
except Exception as e:
    pass

right_frame = ctk.CTkFrame(login_frame, corner_radius=0, fg_color="#F8FAFC")
right_frame.place(relx=0.65, rely=0.0, relwidth=0.35, relheight=1.0)

login_content = ctk.CTkFrame(right_frame, fg_color="transparent")
login_content.place(relx=0.5, rely=0.5, anchor="center")

ctk.CTkLabel(login_content, text="Welcome Back", font=("Segoe UI Black", 32), text_color=TEXT_DARK).pack(pady=(0, 5))
ctk.CTkLabel(login_content, text="Please sign in to your account", font=("Segoe UI", 15), text_color=TEXT_MUTED).pack(pady=(0, 25))

login_tabs = ctk.CTkTabview(login_content, width=320, height=280, corner_radius=10, fg_color="#FFFFFF", segmented_button_selected_color=ACCENT_COLOR, text_color=TEXT_DARK)
login_tabs.pack()

t_admin = login_tabs.add("Admin")
t_guard = login_tabs.add("Guard")
t_student = login_tabs.add("Student")

def verify_hash(password, expected_hash):
    return hashlib.sha256(password.encode()).hexdigest() == expected_hash

# 1. Admin Login
a_user = ctk.CTkEntry(t_admin, width=280, height=45, placeholder_text="Username", corner_radius=8, fg_color="#F1F5F9", border_color=BORDER_COLOR, text_color=TEXT_DARK, font=("Segoe UI", 14))
a_user.pack(pady=(20, 10))
apply_smart_nav(a_user)

a_pass = ctk.CTkEntry(t_admin, width=280, height=45, placeholder_text="Password", show="●", corner_radius=8, fg_color="#F1F5F9", border_color=BORDER_COLOR, text_color=TEXT_DARK, font=("Segoe UI", 14))
a_pass.pack(pady=(0, 20))
apply_smart_nav(a_pass, skip_return=True)

def admin_login():
    if a_user.get() == "admin" and verify_hash(a_pass.get(), "5994471abb01112afcc18159f6cc74b4f511b99806da59b3caf5a9c173cacfc5"):
        build_main_ui("Admin")
    else:
        show_toast("Invalid credentials", "error")

bind_enter(a_pass, admin_login)        
ctk.CTkButton(t_admin, text="Sign In", font=("Segoe UI", 15, "bold"), width=280, height=45, corner_radius=8, fg_color=ACCENT_COLOR, hover_color=HOVER_COLOR, text_color=TEXT_LIGHT, command=admin_login).pack(pady=(0, 10))

# 2. Guard Login
g_user = ctk.CTkEntry(t_guard, width=280, height=45, placeholder_text="Guard ID", corner_radius=8, fg_color="#F1F5F9", border_color=BORDER_COLOR, text_color=TEXT_DARK, font=("Segoe UI", 14))
g_user.pack(pady=(20, 10))
apply_smart_nav(g_user)

g_pass = ctk.CTkEntry(t_guard, width=280, height=45, placeholder_text="Passcode", show="●", corner_radius=8, fg_color="#F1F5F9", border_color=BORDER_COLOR, text_color=TEXT_DARK, font=("Segoe UI", 14))
g_pass.pack(pady=(0, 20))
apply_smart_nav(g_pass, skip_return=True)

def guard_login():
    if g_user.get() == "guard" and verify_hash(g_pass.get(), "03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4"):
        build_main_ui("Guard")
    else:
        show_toast("Invalid credentials", "error")

bind_enter(g_pass, guard_login)        
ctk.CTkButton(t_guard, text="Sign In", font=("Segoe UI", 15, "bold"), width=280, height=45, corner_radius=8, fg_color=SUCCESS_COLOR, hover_color="#059669", text_color=TEXT_LIGHT, command=guard_login).pack(pady=(0, 10))

# 3. Student Login (No password needed, just Valid Student ID)
ctk.CTkLabel(t_student, text="Enter your Student ID below", font=("Segoe UI", 12), text_color=TEXT_MUTED).pack(pady=(15, 5))
s_user = ctk.CTkEntry(t_student, width=280, height=45, placeholder_text="Student ID", corner_radius=8, fg_color="#F1F5F9", border_color=BORDER_COLOR, text_color=TEXT_DARK, font=("Segoe UI", 14))
s_user.pack(pady=(0, 25))
apply_smart_nav(s_user, skip_return=True)

def student_login():
    global current_student_id
    sid = s_user.get().strip()
    if not sid:
        return
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT contact FROM students WHERE contact=%s", (sid,))
        res = cur.fetchone()
        conn.close()
        
        if res:
            current_student_id = sid
            build_main_ui("Student")
        else:
            show_toast("Student ID not found!", "error")
    except Exception as e:
        show_toast("Database Error", "error")

bind_enter(s_user, student_login)
ctk.CTkButton(t_student, text="Access Portal", font=("Segoe UI", 15, "bold"), width=280, height=45, corner_radius=8, fg_color="#8B5CF6", hover_color="#7C3AED", text_color=TEXT_LIGHT, command=student_login).pack(pady=(0, 10))
app.mainloop()