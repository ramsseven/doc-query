# Dev Container Configuration

This dev container provides a complete development environment for the Document RAG project.

## Features

- **Python 3.12** pre-installed
- **VS Code Extensions** for Python development, including:
  - Python language support
  - Pylance for enhanced IntelliSense
  - Debugger support
  - Jupyter notebook support
  - GitHub Copilot (if you have access)
- **Port Forwarding**: Streamlit (port 8501) automatically forwarded
- **Git** with Zsh and Oh My Zsh for enhanced terminal experience
- **Automatic dependency installation** via requirements.txt

## Getting Started

1. Install [Docker Desktop](https://www.docker.com/products/docker-desktop)
2. Install the [Dev Containers extension](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers) in VS Code
3. Open this project in VS Code
4. Press **F1** and select **Dev Containers: Reopen in Container**
5. Wait for the container to build and dependencies to install

## Running the Application

Once inside the dev container:

```bash
# Run the Streamlit app
streamlit run app/streamlit_app.py

# Run tests
pytest

# Process PDFs
python scripts/setup_db.py
```

## Environment Variables

Create a `.env` file in the project root with your API keys:

```env
OPENAI_API_KEY=your_api_key_here
```

## Customization

To add more Python packages, update `requirements.txt` and rebuild the container:
- Press **F1** → **Dev Containers: Rebuild Container**
