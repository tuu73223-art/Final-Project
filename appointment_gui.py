import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from appointment_scheduler import AppointmentScheduler


class AppointmentApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Appointment Scheduler")
        self.root.geometry("700x500")
        self.scheduler = AppointmentScheduler()
        self.patient_name_var = tk.StringVar()
        self.doctor_name_var = tk.StringVar()
        self.date_var = tk.StringVar()
        self.time_var = tk.StringVar()
        self.reason_var = tk.StringVar()
        self.availability_var = tk.StringVar(
            value="Weekdays, 09:00-17:00; 30-minute appointments."
        )
        self.build_ui()
        self.doctor_name_var.trace_add("write", self.invalidate_times)
        self.date_var.trace_add("write", self.invalidate_times)
        self.refresh_appointments()

    def build_ui(self):
        form_frame = ttk.Frame(self.root, padding=10)
        form_frame.pack(fill="x", padx=10, pady=10)

        def add_row(label_text):
            row = ttk.Frame(form_frame)
            row.pack(fill="x", pady=4)
            ttk.Label(row, text=label_text, width=18).pack(side="left")
            return row

        for label_text, variable in [
            ("Patient name", self.patient_name_var),
            ("Doctor name", self.doctor_name_var),
        ]:
            ttk.Entry(add_row(label_text), textvariable=variable).pack(
                side="left", fill="x", expand=True
            )
        date_row = add_row("Date (YYYY-MM-DD)")
        self.date_combo = ttk.Combobox(date_row, textvariable=self.date_var)
        self.date_combo.pack(side="left", fill="x", expand=True)
        self.date_combo.bind("<<ComboboxSelected>>", self.show_available_times)
        ttk.Button(
            date_row, text="Find Available Times", command=self.show_available_times
        ).pack(side="left", padx=(8, 0))
        self.time_combo = ttk.Combobox(
            add_row("Available time"),
            textvariable=self.time_var,
            state="readonly",
            postcommand=self.ensure_available_times,
        )
        self.time_combo.pack(side="left", fill="x", expand=True)
        ttk.Label(form_frame, textvariable=self.availability_var).pack(anchor="w")
        ttk.Entry(add_row("Reason"), textvariable=self.reason_var).pack(
            side="left", fill="x", expand=True
        )
        button_row = ttk.Frame(form_frame)
        button_row.pack(fill="x", pady=8)
        add_button = ttk.Button(
            button_row, text="Add Appointment", command=self.add_appointment
        )
        add_button.pack(side="left", padx=(0, 8))
        refresh_button = ttk.Button(
            button_row, text="Refresh", command=self.refresh_appointments
        )
        refresh_button.pack(side="left")
        list_frame = ttk.Frame(self.root, padding=(10, 0, 10, 10))
        list_frame.pack(fill="both", expand=True)
        ttk.Label(list_frame, text="Appointments (Ctrl-click to select multiple)").pack(
            anchor="w"
        )
        cancel_button_row = ttk.Frame(list_frame)
        cancel_button_row.pack(fill="x", pady=(6, 8))
        cancel_button = ttk.Button(
            cancel_button_row,
            text="Cancel Selected",
            command=self.cancel_selected_appointment,
        )
        cancel_button.pack(side="right", padx=(8, 0))
        cancel_by_name_button = ttk.Button(
            cancel_button_row,
            text="Cancel by Patient Name",
            command=self.cancel_appointment_by_name,
        )
        cancel_by_name_button.pack(side="right")
        self.appointment_list = tk.Listbox(
            list_frame, height=16, selectmode=tk.EXTENDED, exportselection=False
        )
        self.appointment_list.pack(fill="both", expand=True, pady=(0, 8))

    def invalidate_times(self, *_):
        self.time_var.set("")
        self.time_combo["values"] = ()
        self.date_combo["values"] = ()
        self.availability_var.set("Weekdays, 09:00-17:00; 30-minute appointments.")

    def find_available_times(self, _event=None):
        doctor_name = self.doctor_name_var.get()
        date_text = self.date_var.get()
        self.invalidate_times()
        try:
            self.scheduler.reload_appointments()
            available = self.scheduler.available_times(doctor_name, date_text)
            self.time_combo["values"] = available
            if available:
                self.availability_var.set("Select an available time.")
            else:
                dates = self.scheduler.next_available_dates(doctor_name, date_text)
                self.date_combo["values"] = dates
                if dates:
                    self.availability_var.set(
                        "No openings on this date. Choose a suggested date from the list."
                    )
                else:
                    self.availability_var.set(
                        "No openings on this date; no later dates are available."
                    )
        except ValueError as error:
            messagebox.showerror("Error", str(error))

    def ensure_available_times(self):
        if not self.time_combo["values"]:
            self.find_available_times()

    def show_available_times(self, _event=None):
        self.find_available_times()
        if self.time_combo["values"]:
            combo = self.time_combo
        elif self.date_combo["values"]:
            combo = self.date_combo
        else:
            return
        # Tkinter does not expose a public method to open a combobox dropdown.
        combo.tk.call("ttk::combobox::Post", combo)

    def refresh_appointments(self):
        self.appointment_list.delete(0, tk.END)
        appointments = self.scheduler.list_appointments()
        for appointment in appointments:
            text = (
                f"{appointment.appointment_id}: {appointment.patient_name} | "
                f"{appointment.doctor_name} | {appointment.date} | {appointment.time}"
            )
            self.appointment_list.insert(tk.END, text)

    def add_appointment(self):
        patient_name = self.patient_name_var.get()
        doctor_name = self.doctor_name_var.get()
        date_text = self.date_var.get()
        time_text = self.time_var.get()
        reason = self.reason_var.get()
        try:
            self.scheduler.reload_appointments()
            if time_text not in self.scheduler.available_times(doctor_name, date_text):
                self.invalidate_times()
                raise ValueError(
                    "Select an available time. If availability has changed, "
                    "find available times again."
                )
            self.scheduler.add_appointment(
                patient_name, doctor_name, date_text, time_text, reason
            )
            self.clear_form()
            self.refresh_appointments()
            messagebox.showinfo("Success", "Appointment added successfully.")
        except ValueError as error:
            messagebox.showerror("Error", str(error))

    def cancel_selected_appointment(self):
        selected_indices = self.appointment_list.curselection()
        if not selected_indices:
            messagebox.showwarning("No selection", "Select an appointment first.")
            return
        try:
            appointment_ids = [
                int(self.appointment_list.get(index).split(":", 1)[0])
                for index in selected_indices
            ]
            by_id = {
                appointment.appointment_id: appointment
                for appointment in self.scheduler.list_appointments()
            }
            for appointment_id in appointment_ids:
                if appointment_id not in by_id:
                    raise ValueError(f"Appointment {appointment_id} not found.")
            appointments = [by_id[appointment_id] for appointment_id in appointment_ids]
            if len(appointments) == 1:
                confirmed = self.confirm_cancellation(appointments[0])
            else:
                details = "\n".join(
                    f"#{item.appointment_id}: {item.patient_name} | "
                    f"{item.doctor_name} | {item.date} | {item.time}"
                    for item in appointments
                )
                confirmed = messagebox.askyesno(
                    "Confirm Cancellation",
                    f"Cancel these {len(appointments)} appointments?\n\n{details}",
                    parent=self.root,
                    icon=messagebox.WARNING,
                    default=messagebox.NO,
                )
            if not confirmed:
                return
            self.scheduler.cancel_appointments(appointment_ids)
            self.refresh_appointments()
            if len(appointment_ids) == 1:
                text = f"Appointment #{appointment_ids[0]} was cancelled."
            else:
                text = f"{len(appointment_ids)} appointments were cancelled."
            messagebox.showinfo("Cancelled", text)
        except (ValueError, OSError) as error:
            messagebox.showerror("Error", str(error))

    def cancel_appointment_by_name(self):
        patient_name = simpledialog.askstring(
            "Cancel Appointment",
            "Enter the patient's name:",
            parent=self.root,
        )
        if patient_name is None:
            return
        normalized_name = patient_name.strip().lower()
        matches = [
            appointment
            for appointment in self.scheduler.list_appointments()
            if appointment.patient_name.lower() == normalized_name
        ]
        if not matches:
            messagebox.showerror(
                "Error", f"No appointments found for {patient_name.strip()}."
            )
            return
        if len(matches) > 1:
            messagebox.showerror(
                "Error",
                f"Multiple appointments found for {patient_name.strip()}; "
                "cancel by appointment ID.",
            )
            return
        appointment = matches[0]
        if not self.confirm_cancellation(appointment):
            return
        try:
            cancelled = self.scheduler.cancel_appointment(appointment.appointment_id)
            self.refresh_appointments()
            messagebox.showinfo(
                "Cancelled",
                f"Appointment #{cancelled.appointment_id} for "
                f"{cancelled.patient_name} was cancelled.",
            )
        except ValueError as error:
            messagebox.showerror("Error", str(error))

    def confirm_cancellation(self, appointment):
        return messagebox.askyesno(
            "Confirm Cancellation",
            "Cancel this appointment?\n\n"
            f"Patient: {appointment.patient_name}\n"
            f"Doctor: {appointment.doctor_name}\n"
            f"Date: {appointment.date}\n"
            f"Time: {appointment.time}",
            parent=self.root,
            icon=messagebox.WARNING,
            default=messagebox.NO,
        )

    def clear_form(self):
        self.patient_name_var.set("")
        self.doctor_name_var.set("")
        self.date_var.set("")
        self.time_var.set("")
        self.reason_var.set("")
        self.date_combo["values"] = ()


def main():
    root = tk.Tk()
    app = AppointmentApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
