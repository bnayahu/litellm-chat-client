import streamlit as st
import os
import json
import yaml
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables
load_dotenv()

# Configuration
LOGS_DIR = Path("logs")
CONFIG_FILE = Path("config.yaml")

# Ensure logs directory exists
LOGS_DIR.mkdir(exist_ok=True)


def load_config():
    """Load configuration from config.yaml"""
    try:
        with open(CONFIG_FILE, 'r') as f:
            return yaml.safe_load(f)
    except Exception as e:
        st.error(f"Error loading config.yaml: {e}")
        return {"models": [], "default_model": None}


def get_available_models(client):
    """
    Query LiteLLM proxy for available models.
    Falls back to config.yaml if query fails.
    Sorts models by name, ignoring case and prefix before '/'.
    """
    def get_sort_key(model):
        """Extract sort key from model name, ignoring prefix before '/' and case"""
        name = model.get("name", model.get("id", ""))
        # If there's a '/', take the part after it, otherwise use the whole name
        if '/' in name:
            name = name.split('/', 1)[1]
        return name.lower()
    
    try:
        # Try to get models from the API
        models_response = client.models.list()
        models = [{"id": model.id, "name": model.id} for model in models_response.data]
        # Sort models by name
        models.sort(key=get_sort_key)
        return models, "proxy"
    except Exception as e:
        st.warning(f"Could not fetch models from proxy: {e}. Using config.yaml fallback.")
        config = load_config()
        models = config.get("models", [])
        # Sort models by name
        models.sort(key=get_sort_key)
        return models, "config"


def generate_session_id():
    """Generate a unique session ID"""
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def create_log_file(model_id, session_id):
    """Create a new log file for the session"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    # Sanitize model_id for filename
    safe_model_id = model_id.replace("/", "_").replace(":", "_")
    filename = f"chat_{timestamp}_{safe_model_id}.jsonl"
    return LOGS_DIR / filename


def log_message(log_file, role, content, model, session_id, attachments=None):
    """Append a message to the log file in JSONL format"""
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "role": role,
        "content": content,
        "model": model,
        "session_id": session_id
    }
    
    if attachments:
        log_entry["attachments"] = attachments
    
    try:
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
    except Exception as e:
        st.error(f"Error logging message: {e}")


def process_uploaded_file(uploaded_file):
    """Process an uploaded file and return its content as text"""
    try:
        # Get file extension
        file_extension = uploaded_file.name.split('.')[-1].lower()
        
        # Read file content based on type
        if file_extension in ['txt', 'md', 'py', 'js', 'html', 'css', 'json', 'yaml', 'yml', 'xml', 'csv']:
            # Text files
            content = uploaded_file.read().decode('utf-8')
        elif file_extension == 'pdf':
            # PDF files - basic text extraction
            st.warning("PDF support is basic. For better results, convert to text first.")
            content = uploaded_file.read().decode('utf-8', errors='ignore')
        else:
            # Binary or unknown files
            content = f"[Binary file: {uploaded_file.name}]"
        
        return {
            "name": uploaded_file.name,
            "type": uploaded_file.type,
            "size": uploaded_file.size,
            "content": content
        }
    except Exception as e:
        st.error(f"Error processing file {uploaded_file.name}: {e}")
        return None


def format_message_with_attachments(prompt, attachments):
    """Format a message with file attachments"""
    if not attachments:
        return prompt
    
    formatted_message = prompt + "\n\n"
    
    for attachment in attachments:
        formatted_message += f"\n--- Attached File: {attachment['name']} ---\n"
        formatted_message += attachment['content']
        formatted_message += f"\n--- End of {attachment['name']} ---\n"
    
    return formatted_message


def initialize_session_state():
    """Initialize Streamlit session state variables"""
    if 'messages' not in st.session_state:
        st.session_state.messages = []
    if 'session_id' not in st.session_state:
        st.session_state.session_id = generate_session_id()
    if 'current_model' not in st.session_state:
        st.session_state.current_model = None
    if 'log_file' not in st.session_state:
        st.session_state.log_file = None
    if 'uploaded_files' not in st.session_state:
        st.session_state.uploaded_files = []


def new_session():
    """Start a new chat session"""
    st.session_state.messages = []
    st.session_state.session_id = generate_session_id()
    st.session_state.uploaded_files = []
    if st.session_state.current_model:
        st.session_state.log_file = create_log_file(
            st.session_state.current_model,
            st.session_state.session_id
        )


def main():
    # Page configuration
    st.set_page_config(
        page_title="LiteLLM Chat Client",
        page_icon="💬",
        layout="wide"
    )
    
    # Initialize session state
    initialize_session_state()
    
    # Check for required environment variables
    api_key = os.getenv("OPENAI_API_KEY")
    api_base = os.getenv("OPENAI_API_BASE")
    
    if not api_key or not api_base:
        st.error("⚠️ Missing configuration! Please set OPENAI_API_KEY and OPENAI_API_BASE in your .env file.")
        st.info("Copy .env.example to .env and fill in your credentials.")
        st.stop()
    
    # Initialize OpenAI client
    client = OpenAI(
        api_key=api_key,
        base_url=api_base
    )
    
    # Sidebar
    with st.sidebar:
        st.title("💬 Chat Settings")
        
        # Get available models
        models, source = get_available_models(client)
        
        if not models:
            st.error("No models available. Please check your configuration.")
            st.stop()
        
        # Model selection
        model_options = {model['name']: model['id'] for model in models}
        
        # Load default model from config
        config = load_config()
        default_model = config.get('default_model')
        default_index = 0
        
        if default_model:
            # Find index of default model
            for idx, model in enumerate(models):
                if model['id'] == default_model:
                    default_index = idx
                    break
        
        selected_model_name = st.selectbox(
            "Select Model",
            options=list(model_options.keys()),
            index=default_index,
            help=f"Models loaded from: {source}"
        )
        
        selected_model_id = model_options[selected_model_name]
        
        # Check if model changed
        if selected_model_id != st.session_state.current_model:
            st.session_state.current_model = selected_model_id
            st.session_state.messages = []
            st.session_state.session_id = generate_session_id()
            st.session_state.log_file = create_log_file(
                selected_model_id,
                st.session_state.session_id
            )
            st.rerun()
        
        st.divider()
        
        # Session info
        st.subheader("Session Info")
        st.text(f"Session ID: {st.session_state.session_id}")
        st.text(f"Model: {selected_model_name}")
        if st.session_state.log_file:
            st.text(f"Log: {st.session_state.log_file.name}")
        
        st.divider()
        
        # New session button
        if st.button("🔄 New Session", use_container_width=True):
            new_session()
            st.rerun()
        
        st.divider()
        
        # Stats
        st.subheader("Statistics")
        st.text(f"Messages: {len(st.session_state.messages)}")
    
    # Main chat interface
    st.title("💬 LiteLLM Chat Client")
    st.caption(f"Connected to: {api_base}")
    
    # Display chat messages
    for idx, message in enumerate(st.session_state.messages):
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            
            # Copy button for each message
            if st.button("📋 Copy", key=f"copy_{idx}", help="Copy message to clipboard", use_container_width=False):
                # Store the message to copy in session state
                st.session_state[f"copied_message_{idx}"] = message["content"]
                st.toast("✅ Message copied to clipboard!", icon="✅")
            
            # Display the message in a hidden code block for easy copying
            if f"copied_message_{idx}" in st.session_state:
                with st.expander("📋 Click to copy", expanded=False):
                    st.code(st.session_state[f"copied_message_{idx}"], language=None)
                # Clear the copied message after displaying
                del st.session_state[f"copied_message_{idx}"]
            
            # Display attachment info if present
            if "attachments" in message and message["attachments"]:
                with st.expander(f"📎 {len(message['attachments'])} file(s) attached"):
                    for att in message["attachments"]:
                        st.text(f"• {att['name']} ({att['size']} bytes)")
    
    # File upload section
    uploaded_files = st.file_uploader(
        "📎 Attach files (optional)",
        accept_multiple_files=True,
        help="Upload text files, code, documents, etc. to include in your prompt",
        key="file_uploader"
    )
    
    # Chat input
    if prompt := st.chat_input("Type your message here..."):
        # Process uploaded files
        processed_attachments = []
        if uploaded_files:
            for uploaded_file in uploaded_files:
                processed = process_uploaded_file(uploaded_file)
                if processed:
                    processed_attachments.append(processed)
        
        # Format message with attachments
        full_prompt = format_message_with_attachments(prompt, processed_attachments)
        
        # Create message object
        user_message = {
            "role": "user",
            "content": prompt,
            "full_content": full_prompt
        }
        
        if processed_attachments:
            user_message["attachments"] = [
                {"name": att["name"], "type": att["type"], "size": att["size"]}
                for att in processed_attachments
            ]
        
        # Add user message to chat
        st.session_state.messages.append(user_message)
        
        # Display user message
        with st.chat_message("user"):
            st.markdown(prompt)
            if processed_attachments:
                with st.expander(f"📎 {len(processed_attachments)} file(s) attached"):
                    for att in processed_attachments:
                        st.text(f"• {att['name']} ({att['size']} bytes)")
        
        # Log user message
        if st.session_state.log_file:
            log_message(
                st.session_state.log_file,
                "user",
                prompt,
                st.session_state.current_model,
                st.session_state.session_id,
                user_message.get("attachments")
            )
        
        # Get assistant response
        with st.chat_message("assistant"):
            message_placeholder = st.empty()
            full_response = ""
            
            try:
                # Call LiteLLM proxy
                # Use full_content if available (includes attachments), otherwise use content
                stream = client.chat.completions.create(
                    model=st.session_state.current_model,
                    messages=[
                        {"role": m["role"], "content": m.get("full_content", m["content"])}
                        for m in st.session_state.messages
                    ],
                    stream=True
                )
                
                # Stream the response
                for chunk in stream:
                    if chunk.choices[0].delta.content is not None:
                        full_response += chunk.choices[0].delta.content
                        message_placeholder.markdown(full_response + "▌")
                
                message_placeholder.markdown(full_response)
                
            except Exception as e:
                error_message = f"Error: {str(e)}"
                message_placeholder.error(error_message)
                full_response = error_message
        
        # Add assistant response to chat history
        st.session_state.messages.append({"role": "assistant", "content": full_response})
        
        # Log assistant message
        if st.session_state.log_file:
            log_message(
                st.session_state.log_file,
                "assistant",
                full_response,
                st.session_state.current_model,
                st.session_state.session_id
            )


if __name__ == "__main__":
    main()

# Made with Bob
