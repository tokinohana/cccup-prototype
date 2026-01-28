from flask import Blueprint

# Create the blueprint
api_bp = Blueprint('api_bp', __name__)

# Import routes after creating the blueprint to avoid circular imports
from .routes import masbot, matches

# This ensures the routes are registered with the blueprint
# No need to do anything else as the route decorators will register the routes
