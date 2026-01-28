from flask import render_template, session, redirect, url_for
from datetime import datetime
from webapp.masbot import masbot_bp
from webapp.masbot.service import service
from flask_wtf.csrf import generate_csrf

@masbot_bp.route("/ask", methods=["GET"])
def ask_page():
    csrf_token = generate_csrf()
    chat_history = []
    
    # Get conversation from service
    conversation = service.get_conversation()
    
    # Convert conversation format for the view (skip system prompt)
    for msg in conversation[1:]:
        if msg['role'] in ['user', 'bot']:
            ts_str = msg.get('timestamp')
            try:
                ts = datetime.fromisoformat(ts_str) if ts_str else None
                formatted_time = ts.strftime("%I:%M %p") if ts else "Now"
            except (ValueError, TypeError):
                formatted_time = "Now"
                
            chat_history.append({
                'role': msg['role'],
                'message': msg['content'],
                'formatted_time': formatted_time
            })
    
    return render_template("masbot/ask.html", csrf_token=csrf_token, chat_history=chat_history)

@masbot_bp.route("/")
def redirect_ask():
    return redirect(url_for("masbot_bp.ask_page"))