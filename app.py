from flask import Flask, request, jsonify, render_template
import json
from fuzzywuzzy import process
import re

app = Flask(__name__)

# -------- LOAD DATA --------
with open("data.json", "r", encoding="utf-8") as f:
    data = json.load(f)


# -------- MATCH FUNCTION --------
def best_match(query, choices, threshold=60):
    result = process.extractOne(query, choices)
    if result:
        match, score = result
        if score >= threshold:
            return match
    return None


# -------- FORMAT RESPONSE --------
def format_response(title, items):
    response = f"📌 {title}\n"
    for i in items:
        response += f"• {i}\n"
    return response


# -------- CHATBOT LOGIC --------
def get_answer(message):
    if not message:
        return "⚠️ Please enter a valid question."

    msg = message.lower().strip()

    # Normalization
    msg = msg.replace("ece", "e & c")
    msg = msg.replace("comp", "computer")
    msg = msg.replace("placeement", "placement")
    msg = msg.replace("rd", "road")
    msg = msg.replace("nashik rd", "nashik road")

    # -------- GREETING --------
    if any(greet in msg for greet in ["hi", "hello", "hey", "hii"]):
        return """👋 Welcome to SVIT Chatbot!

You can ask:
• Bus routes (e.g. bus from sinnar)
• Placement (e.g. placement of IT)
• Staff / HOD
• Fees
• Library
• Events (e.g. what on 1 january)
• Admission documents
"""

    # -------- COLLEGE INFO --------
    if "college" in msg or "name of college" in msg or "institute" in msg:

        institute_name = data["institute_name"]

        address = data["contact_info"]["address"]

        phone = data["contact_info"]["phone"]

        return format_response(
            "Institute Information",
            [
                f"Name: {institute_name}",
                f"Address: {address}",
                f"Phone: {phone}"
            ]
        )

    # -------- BUS --------
    if "bus" in msg:
        for bus in data["bus_routes"]:
            route = bus["route"].lower()

            if any(word in route for word in msg.split()):
                stops = [s["stop"] for s in bus["stops"]]
                return format_response(
                    f"Bus Route: {bus['route']}",
                    [
                        f"Bus No: {bus['bus_no']}",
                        f"Stops: {', '.join(stops)}"
                    ]
                )

            for stop in bus["stops"]:
                stop_name = stop["stop"].lower()
                if any(word in stop_name for word in msg.split()):
                    stops = [s["stop"] for s in bus["stops"]]
                    return format_response(
                        f"Bus from {stop['stop']}",
                        [
                            f"Route: {bus['route']}",
                            f"Bus No: {bus['bus_no']}",
                            f"Stops: {', '.join(stops)}"
                        ]
                    )

        return "❌ No bus found."

    # -------- PLACEMENT --------
    if "placement" in msg:
        dept_map = {
            "computer": "Computer Engineering",
            "it": "Information Technology",
            "information technology": "Information Technology",
            "chemical": "Chemical Engineering",
            "mba": "MBA",
            "ece": "E & C",
            "e & c": "E & C",
            "overall": "overall"
        }

        for key in dept_map:
            if key in msg:
                dept_name = dept_map[key]

                if dept_name not in data["placement_data"]:
                    return "❌ No placement data found."

                dept = data["placement_data"][dept_name]

                items = []
                for year, info in dept.items():
                    items.append(
                        f"{year} → Students: {info['students']}, "
                        f"Placed: {info['placements']}, "
                        f"Internships: {info['internships']}"
                    )

                return format_response(f"{dept_name} Placement", items)

        items = []
        for year, info in data["placement_data"]["overall"].items():
            items.append(
                f"{year} → Students: {info['students']}, Placed: {info['placements']}"
            )
        return format_response("Overall Placement", items)

    # -------- BRANCH --------
    if "branch" in msg or "department" in msg:
        branches = data["branches"]["list"]

        if "how many" in msg or "total" in msg:
            return format_response(
                "Total Branches",
                [f"{data['branches']['total']} branches available"]
            )

        for b in branches:
            if b.lower() in msg:
                return format_response("Branch Found", [b])

        return format_response("Available Branches", branches)

    # -------- STAFF / HOD --------
    if "staff" in msg or "hod" in msg:
        dept_map = {
            "computer": "Computer",
            "it": "Information Technology",
            "information technology": "Information Technology",
            "chemical": "Chemical",
            "ece": "E & C",
            "e & c": "E & C",
            "mba": "MBA",
            "first year": "First Year"
        }

        for key in dept_map:
            if key in msg:
                dept = dept_map[key]

                hod = data["hods"].get(dept, {})
                staff = data["Staff"].get(dept, [])

                items = []

                if hod:
                    items.append(f"HOD: {hod.get('Name')} ({hod.get('Mobile')})")

                for s in staff:
                    items.append(
                        f"{s['Name']} - {s['Designation']} ({s['Mobile']})"
                    )

                return format_response(f"{dept} Staff", items)

        return "❌ Department not found."

    # -------- EVENTS --------
    if "date" in msg or "event" in msg or "exam" in msg:
        calendar = data["academic_calendar"]

        for date, events in calendar.items():
            if any(word in msg for word in date.lower().split()):
                return format_response(f"Events on {date}", events)

        if "exam" in msg:
            items = []
            for date, events in calendar.items():
                for e in events:
                    if "exam" in e.lower():
                        items.append(f"{date} → {e}")
            return format_response("Exam Schedule", items)

    # -------- FEES --------
    if "fees" in msg:
        items = []
        for f in data["fees_data"]["fees"]:
            items.append(f"{f['details']} → ₹{f['UG_BE']}")
        return format_response("Fees", items)

    # -------- LIBRARY --------
    if "library" in msg:
        lib = data["library"]
        return format_response("Library Info", [
            f"Volumes: {lib['general']['total_volumes']}",
            f"Titles: {lib['general']['total_titles']}",
            f"Timing: {lib['facilities']['library_timing']}",
            f"Seating: {lib['facilities']['seating_capacity']}"
        ])

    # -------- STUDENT COUNT --------
    if "student" in msg:
        items = []
        for dept, count in data["student_count"].items():
            items.append(f"{dept}: {count}")
        return format_response("Student Count", items)

    # -------- ADMISSION DOCUMENTS --------
    if "document" in msg or "admission" in msg:
        docs = data["admission_documents"]["documents"]

        if "first" in msg:
            return f"📌 First Document\n• {docs[0]['document']}"

        if "last" in msg:
            return f"📌 Last Document\n• {docs[-1]['document']}"

        range_match = re.search(r'(\d+)\s*(to|-)\s*(\d+)', msg)

        if range_match:
            start = int(range_match.group(1))
            end = int(range_match.group(3))

            items = [
                f"{d['sr_no']}. {d['document']}"
                for d in docs if start <= d["sr_no"] <= end
            ]

            return format_response(f"Documents {start} to {end}", items)

        number = re.search(r'\d+', msg)

        if number:
            num = int(number.group())

            for d in docs:
                if d["sr_no"] == num:
                    return f"📌 Document {num}\n• {d['document']}"

            return "❌ Document number not found."

        if "important" in msg:
            keywords = ["scorecard", "mark", "certificate", "aadhar"]

            items = [
                f"{d['sr_no']}. {d['document']}"
                for d in docs
                if any(k in d["document"].lower() for k in keywords)
            ]

            return format_response("Important Documents", items)

        items = [f"{d['sr_no']}. {d['document']}" for d in docs]

        return format_response("Documents Required", items)

    # -------- FAQ --------
    faq = data.get("faq", {})

    for question, answer in faq.items():
        if question in msg:
            return format_response("FAQ", [answer])

    return "🤖 Sorry, I didn't understand. Try asking about bus, placement, staff, fees, or events."


# -------- ROUTES --------
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    message = request.json.get("message")
    reply = get_answer(message)
    return jsonify({"response": reply})


# -------- API ROUTE --------
@app.route("/api/chat", methods=["POST"])
def chat_api():
    try:
        data_req = request.get_json()

        if not data_req:
            return jsonify({"error": "No data received"}), 400

        message = data_req.get("message")

        if not message or message.strip() == "":
            return jsonify({"response": "⚠️ Please enter a valid question."})

        reply = get_answer(message)

        return jsonify({
            "query": message,
            "response": reply,
            "status": "success"
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)