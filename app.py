from flask import Flask, render_template, send_file
import pandas as pd
import io

app = Flask(__name__)

rooms = [
    {"name": "Lab Komputer 1", "capacity": 40, "equipment": ["pc", "sql", "adobe"]},
    {"name": "Lab Komputer 2", "capacity": 35, "equipment": ["pc", "sql"]},
    {"name": "Lab Elektronika", "capacity": 25, "equipment": ["oscilloscope"]}
]


df = pd.read_csv("sessions (1).csv")
sessions = df.to_dict(orient="records")


sessions.sort(
    key=lambda x: (
        -x["size"],
        -len(str(x["req_equipment"]).split(";")),
        -len(str(x["allowed_slots"]).split(";"))
    )
)

solution = []       
final_result = []    


def time_collision(session, day, slot):
    for s in solution:
        if s["day"] == day and s["slot"] == slot:
            if s["teacher"] == session["teacher"]:
                return f"Bertabrakan dengan {s['session']} (dosen sama, {day} slot {slot})"
            return f"Bertabrakan dengan {s['session']} (waktu sama, {day} slot {slot})"
    return None

def resource_ok(session, room):
    if session["size"] > room["capacity"]:
        return False

    required = set(str(session["req_equipment"]).split(";"))
    return required.issubset(set(room["equipment"]))


def backtrack(i):
    
    if i == len(sessions):
        return True

    session = sessions[i]
    allowed_days = str(session["allowed_days"]).split(";")
    allowed_slots = list(map(int, str(session["allowed_slots"]).split(";")))


    for day in allowed_days:
        for slot in allowed_slots:

        
            collision = time_collision(session, day, slot)
            if collision:
                continue

        
            for room in rooms:
                if not resource_ok(session, room):
                    continue

                entry = {
                    "session": session["name"],
                    "group": session["group"],
                    "teacher": session["teacher"],
                    "room": room["name"],
                    "day": day,
                    "slot": slot,
                    "status": "VALID",
                    "conflict_reason": "-"
                }

                solution.append(entry)

        
                if backtrack(i + 1):
                    return True

                # ⬅️ BACKTRACK
                solution.pop()


    collision_reason = None

    for day in allowed_days:
        for slot in allowed_slots:
            collision_reason = time_collision(session, day, slot)
            if collision_reason:
                break
        if collision_reason:
            break

    if collision_reason:
        final_result.append({
            "session": session["name"],
            "group": session["group"],
            "teacher": session["teacher"],
            "room": "-",
            "day": "-",
            "slot": "-",
            "status": "TABRAKAN",
            "conflict_reason": collision_reason
        })
    else:
        final_result.append({
            "session": session["name"],
            "group": session["group"],
            "teacher": session["teacher"],
            "room": "-",
            "day": "-",
            "slot": "-",
            "status": "TIDAK TERJADWAL",
            "conflict_reason": "Tidak ada lab yang memenuhi kapasitas atau equipment"
        })

    # tetap lanjut ke sesi berikutnya
    return backtrack(i + 1)

@app.route("/")
def index():
    solution.clear()
    final_result.clear()
    backtrack(0)

    # gabungkan hasil VALID + TABRAKAN
    final_result.extend(solution)

    return render_template("index.html", schedule=final_result)

@app.route("/export/<fmt>")
def export(fmt):
    df_export = pd.DataFrame(final_result)

    if fmt == "csv":
        buf = io.StringIO()
        df_export.to_csv(buf, index=False)
        buf.seek(0)
        return send_file(
            io.BytesIO(buf.getvalue().encode()),
            mimetype="text/csv",
            as_attachment=True,
            download_name="jadwal_lab.csv"
        )

    if fmt == "excel":
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            df_export.to_excel(writer, index=False)
        buf.seek(0)
        return send_file(
            buf,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name="jadwal_lab.xlsx"
        )

    return "Format tidak didukung", 400

if __name__ == "__main__":
    app.run(debug=True)
