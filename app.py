from flask import Flask, request, jsonify, render_template
import json
from fuzzywuzzy import process
import re

app = Flask(__name__)


with open("data.json", "r", encoding="utf-8") as f:
    data = json.load(f)



def best_match(query, choices, threshold=60):
    result = process.extractOne(query, choices)
    if result:
        match, score = result
        if score >= threshold:
            return match
    return None



def format_response(title, items):
    response = f"📌 {title}\n"
    for i in items:
        response += f"• {i}\n"
    return response



def get_answer(message):
    if not message:
        return "⚠️ Please enter a valid question."

    msg = message.lower().strip()

    
    msg = msg.replace("ece", "e & c")
    msg = msg.replace("comp", "computer")
    msg = msg.replace("placeement", "placement")
    msg = msg.replace("rd", "road")
    msg = msg.replace("nashik rd", "nashik road")

    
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
        
    if "principal" in msg:

        principal = data["principal_info"]

        return format_response(
            "Principal Information",
            [
                f"Name: {principal['name']}",
                f"Contact: {principal['contact']}"
            ]
        )

    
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

    
    if "fees" in msg:
        items = []
        for f in data["fees_data"]["fees"]:
            items.append(f"{f['details']} → ₹{f['UG_BE']}")
        return format_response("Fees", items)

    
    if "library" in msg:
        lib = data["library"]
        return format_response("Library Info", [
            f"Volumes: {lib['general']['total_volumes']}",
            f"Titles: {lib['general']['total_titles']}",
            f"Timing: {lib['facilities']['library_timing']}",
            f"Seating: {lib['facilities']['seating_capacity']}"
        ])

   
    if "student" in msg:
        items = []
        for dept, count in data["student_count"].items():
            items.append(f"{dept}: {count}")
        return format_response("Student Count", items)

    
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

   
        
       
    faq = data.get("faq", {})

   
    for question, answer in faq.items():

        if question.lower() in msg:
            return format_response("FAQ", [answer])

  
    if "lab" in msg or "labs" in msg:

        if (
            "chemical" in msg or
            "chemical engg" in msg or
            "chemical engineering" in msg
        ):
            return format_response(
                "FAQ",
                ["There are 5 labs in the Chemical Engineering department."]
            )

        if (
            "computer" in msg or
            "computer engg" in msg or
            "computer engineering" in msg
        ):
            return format_response(
                "FAQ",
                ["There are 6 labs in the Computer Engineering department."]
            )

        if (
            "it" in msg or
            "information technology" in msg
        ):
            return format_response(
                "FAQ",
                ["There are 5 labs in the Information Technology department."]
            )

        if (
            "ece" in msg or
            "e & c" in msg or
            "electronics" in msg
        ):
            return format_response(
                "FAQ",
                ["There are 6 labs in the Electronics and Communication department."]
            )

    # Uniform FAQ
    if "uniform" in msg:
        return format_response(
            "FAQ",
            ["Uniform is compulsory."]
        )

    # Hostel FAQ
    if "hostel" in msg:
        return format_response(
            "FAQ",
            ["Yes, hostel facility is available."]
        )

    # Contact FAQ
    if "contact" in msg:
        return format_response(
            "FAQ",
            ["Phone: +91-253-230-9000"]
        )

    # Fuzzy Match
    faq_match = best_match(msg, faq.keys())

    if faq_match:
        return format_response(
            "FAQ",
            [faq[faq_match]]
        )
    return "🤖 Sorry, I didn't understand. Try asking about bus, placement, staff, fees, or events."



@app.route("/")
def home():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    message = request.json.get("message")
    reply = get_answer(message)
    return jsonify({"response": reply})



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