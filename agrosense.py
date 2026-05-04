import tkinter as tk
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pymongo import MongoClient

# MongoDB connection
client = MongoClient("mongodb://localhost:27017/")
db = client["agrosense_db"]
collection = db["records"]

# Load dataset
data = pd.read_csv(r"D:\UNiPy\python project\archive\data_core.csv")

# Debug: check column names (run once)
print("Columns:", data.columns)

# Encode Soil Type
data["Soil Type"] = data["Soil Type"].astype("category")
soil_categories = dict(enumerate(data["Soil Type"].cat.categories))
soil_map = {v: k for k, v in soil_categories.items()}
data["Soil Type"] = data["Soil Type"].cat.codes

# Recommend + CREATE
def recommend_crop():
    try:
        # Check empty fields
        if (entry_temp.get() == "" or entry_hum.get() == "" or
            entry_moist.get() == "" or entry_n.get() == "" or
            entry_p.get() == "" or entry_k.get() == ""):
            
            result_label.config(text="Please fill all fields!")
            return

        # Convert inputs
        temp = float(entry_temp.get())
        hum = float(entry_hum.get())
        moist = float(entry_moist.get())
        soil = soil_var.get()
        n = float(entry_n.get())
        p = float(entry_p.get())
        k = float(entry_k.get())

        soil_encoded = soil_map.get(soil, 0)

        # NumPy calculation
        data["score"] = (
            np.abs(data["Temparature"] - temp) +
            np.abs(data["Humidity"] - hum) +
            np.abs(data["Moisture"] - moist) +
            np.abs(data["Soil Type"] - soil_encoded) +
            np.abs(data["Nitrogen"] - n) +
            np.abs(data["Phosphorous"] - p) +
            np.abs(data["Potassium"] - k)
        )

        best = data.loc[np.argmin(data["score"])]

        crop = best["Crop Type"]
        fertilizer = best["Fertilizer Name"]
        probability = max(0, round(100 - float(best["score"]), 2))

        # CREATE
        collection.insert_one({
            "temperature": temp,
            "humidity": hum,
            "moisture": moist,
            "soil": soil,
            "nitrogen": n,
            "phosphorous": p,
            "potassium": k,
            "crop": crop,
            "fertilizer": fertilizer,
            "success": probability
        })

        result_label.config(
            text=f"Crop: {crop}\nFertilizer: {fertilizer}\nSuccess: {probability}%"
        )

    except Exception as e:
        result_label.config(text=f"Error: {str(e)}")

# READ
def show_records():
    records = collection.find().sort("_id", -1).limit(3)
    text = "Last Records:\n"
    for r in records:
        text += f"{r['crop']} ({r['success']}%)\n"
    result_label.config(text=text)

# UPDATE
def update_record():
    latest = collection.find_one(sort=[("_id", -1)])
    if latest:
        collection.update_one(
            {"_id": latest["_id"]},
            {"$set": {"updated": True}}
        )
        result_label.config(text="Last record updated!")
    else:
        result_label.config(text="No record found!")

# DELETE
def delete_record():
    latest = collection.find_one(sort=[("_id", -1)])
    if latest:
        collection.delete_one({"_id": latest["_id"]})
        result_label.config(text="Last record deleted!")
    else:
        result_label.config(text="No record found!")

# Graph
def show_graph():
    plt.hist(data["Moisture"])
    plt.title("Soil Moisture Distribution")
    plt.xlabel("Moisture")
    plt.ylabel("Count")
    plt.show()

# GUI
root = tk.Tk()
root.title("AgroSense")
root.geometry("400x600")

tk.Label(root, text="Temperature").pack()
entry_temp = tk.Entry(root)
entry_temp.pack()

tk.Label(root, text="Humidity").pack()
entry_hum = tk.Entry(root)
entry_hum.pack()

tk.Label(root, text="Moisture").pack()
entry_moist = tk.Entry(root)
entry_moist.pack()

tk.Label(root, text="Soil Type").pack()
soil_var = tk.StringVar(value=list(soil_map.keys())[0])
tk.OptionMenu(root, soil_var, *soil_map.keys()).pack()

tk.Label(root, text="Nitrogen").pack()
entry_n = tk.Entry(root)
entry_n.pack()

tk.Label(root, text="Phosphorous").pack()
entry_p = tk.Entry(root)
entry_p.pack()

tk.Label(root, text="Potassium").pack()
entry_k = tk.Entry(root)
entry_k.pack()

# Buttons
tk.Button(root, text="Recommend Crop", command=recommend_crop).pack(pady=5)
tk.Button(root, text="Show Records", command=show_records).pack()
tk.Button(root, text="Update Last Record", command=update_record).pack()
tk.Button(root, text="Delete Last Record", command=delete_record).pack()
tk.Button(root, text="Show Graph", command=show_graph).pack()

result_label = tk.Label(root, text="")
result_label.pack(pady=20)

root.mainloop()