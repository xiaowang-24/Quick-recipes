# -*- coding: utf-8 -*-
"""本地定时提醒系统 - 轻量级，无依赖"""
import json, os, threading, time, schedule
from datetime import datetime, timedelta
from pathlib import Path

DATA_DIR = Path.home() / ".plantcare"
DATA_DIR.mkdir(exist_ok=True)
PLANTS_FILE = DATA_DIR / "my_plants.json"
REMINDERS_FILE = DATA_DIR / "reminders.json"

def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except:
        return default

def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def get_my_plants():
    return load_json(PLANTS_FILE, [])

def add_plant(name, plant_id, water_days=7, fertilize_days=30):
    plants = get_my_plants()
    plants.append({
        "id": str(int(time.time())),
        "name": name,
        "plant_id": plant_id,
        "water_days": water_days,
        "fertilize_days": fertilize_days,
        "last_water": datetime.now().isoformat(),
        "last_fertilize": datetime.now().isoformat(),
        "created": datetime.now().isoformat()
    })
    save_json(PLANTS_FILE, plants)
    return plants[-1]

def remove_plant(plant_uuid):
    plants = get_my_plants()
    plants = [p for p in plants if p["id"] != plant_uuid]
    save_json(PLANTS_FILE, plants)

def get_water_reminders():
    plants = get_my_plants()
    reminders = []
    for p in plants:
        last = datetime.fromisoformat(p["last_water"])
        next_water = last + timedelta(days=p["water_days"])
        days_left = (next_water - datetime.now()).days
        reminders.append({
            "plant": p["name"],
            "type": "浇水",
            "due_in_days": days_left,
            "overdue": days_left < 0,
            "last_date": last.strftime("%m-%d"),
            "next_date": next_water.strftime("%m-%d")
        })
    return sorted(reminders, key=lambda x: x["due_in_days"])

def mark_watered(plant_uuid):
    plants = get_my_plants()
    for p in plants:
        if p["id"] == plant_uuid:
            p["last_water"] = datetime.now().isoformat()
    save_json(PLANTS_FILE, plants)

def mark_fertilized(plant_uuid):
    plants = get_my_plants()
    for p in plants:
        if p["id"] == plant_uuid:
            p["last_fertilize"] = datetime.now().isoformat()
    save_json(PLANTS_FILE, plants)

_reminder_callback = None

def set_reminder_callback(cb):
    global _reminder_callback
    _reminder_callback = cb

def _run_scheduler():
    while True:
        schedule.run_pending()
        if _reminder_callback:
            reminders = get_water_reminders()
            overdue = [r for r in reminders if r["overdue"]]
            if overdue:
                _reminder_callback(overdue)
        time.sleep(3600)

def start_scheduler():
    t = threading.Thread(target=_run_scheduler, daemon=True)
    t.start()
