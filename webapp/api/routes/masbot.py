from flask import request, jsonify, session, redirect, url_for
from datetime import datetime
from webapp.masbot.service import service
from webapp.api import api_bp

@api_bp.route('/chat', methods=['POST'])
def chat():
    # message = request.json.get('message', '').strip()
    # if not message:
    #     return jsonify({'error': 'Pesan kosong'}), 400
    # if len(message) > 600:
    #     return jsonify({'error': 'Pesan terlalu panjang (maks 600 karakter).'}), 400
    try:
        user_input = request.json.get("message", "").strip()
        if len(user_input) > 600:
            return jsonify({'error': 'Pesan terlalu panjang (maks 600 karakter).'}), 400
        response = service.get_bot_response(user_input)
        return jsonify({'response': response})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/clear', methods=['POST'])
def clear_chat():
    service.clear_chat()
    return jsonify({'status': 'success'})