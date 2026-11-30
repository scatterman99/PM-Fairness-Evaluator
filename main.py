import tkinter as tk

root = tk.Tk()

def aggiorna(valore):
    label.config(text=f"Valore: {valore}")

scala = tk.Scale(root, from_=0, to=100, orient="horizontal",
                 resolution=5, length=300, command=aggiorna)
scala.set(50)
scala.pack(padx=20, pady=10)

label = tk.Label(root, text="Valore: 50")
label.pack(pady=10)

root.mainloop()