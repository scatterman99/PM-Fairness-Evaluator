import tkinter as tk

root = tk.Tk()
root.geometry("300x300")

canvas = tk.Canvas(root, width=250, height=300)
canvas.pack(side="left", fill="both", expand=True)

scrollbar = tk.Scrollbar(root, orient="vertical", command=canvas.yview)
scrollbar.pack(side="right", fill="y")

canvas.configure(yscrollcommand=scrollbar.set)

frame = tk.Frame(canvas)
canvas.create_window((0, 0), window=frame, anchor="nw")

frame.bind(
    "<Configure>",
    lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
)

for i in range(30):
    tk.Label(frame, text=f"Item {i+1}").pack(pady=5)

root.mainloop()