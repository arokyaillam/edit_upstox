from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import RedirectResponse, HTMLResponse
import os
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

router = APIRouter(tags=["Authentication"])

API_KEY = os.getenv("UPSTOX_API_KEY")
API_SECRET = os.getenv("UPSTOX_API_SECRET")
REDIRECT_URI = os.getenv("UPSTOX_REDIRECT_URI", "http://localhost:8000/callback")

def update_env_token(token: str):
    """Helper to update .env file with new token."""
    env_path = ".env"
    try:
        with open(env_path, 'r') as f:
            lines = f.readlines()
        
        updated = False
        for i, line in enumerate(lines):
            if line.startswith('UPSTOX_ACCESS_TOKEN='):
                lines[i] = f'UPSTOX_ACCESS_TOKEN={token}\n'
                updated = True
                break
        
        if not updated:
            if lines and not lines[-1].endswith('\n'):
                lines.append('\n')
            lines.append(f'UPSTOX_ACCESS_TOKEN={token}\n')
            
        with open(env_path, 'w') as f:
            f.writelines(lines)
    except Exception as e:
        print(f"Error updating .env: {e}")

@router.get("/login")
async def login():
    """Redirects user to Upstox Login."""
    if not API_KEY:
        raise HTTPException(status_code=500, detail="UPSTOX_API_KEY not set in .env")
        
    auth_url = (
        f"https://api.upstox.com/v2/login/authorization/dialog"
        f"?client_id={API_KEY}"
        f"&redirect_uri={REDIRECT_URI}"
        f"&response_type=code"
    )
    return RedirectResponse(url=auth_url)

@router.get("/callback")
async def callback(code: str):
    """Handles Upstox Callback and exchanges code for token."""
    if not API_SECRET:
        raise HTTPException(status_code=500, detail="UPSTOX_API_SECRET not set in .env")

    url = "https://api.upstox.com/v2/login/authorization/token"
    data = {
        'code': code,
        'client_id': API_KEY,
        'client_secret': API_SECRET,
        'redirect_uri': REDIRECT_URI,
        'grant_type': 'authorization_code'
    }
    headers = {
        'Accept': 'application/json',
        'Content-Type': 'application/x-www-form-urlencoded'
    }

    try:
        response = requests.post(url, data=data, headers=headers)
        response.raise_for_status()
        token_data = response.json()
        access_token = token_data.get('access_token')
        
        # Save to .env
        update_env_token(access_token)
        
        return HTMLResponse(content=f"""
        <html>
            <body style="font-family: Arial; text-align: center; padding: 50px; background-color: #121212; color: white;">
                <h1 style="color: #4CAF50;">✓ Authorization Successful!</h1>
                <p>Token has been saved to .env</p>
                <p><a href="/dashboard/" style="color: #2196F3; font-size: 18px;">Go to Dashboard</a></p>
            </body>
        </html>
        """)
        
    except Exception as e:
        return HTMLResponse(content=f"""
        <html>
            <body style="font-family: Arial; text-align: center; padding: 50px; background-color: #121212; color: white;">
                <h1 style="color: #F44336;">✗ Authorization Failed</h1>
                <p>Error: {str(e)}</p>
                <p><a href="/login" style="color: #2196F3;">Try Again</a></p>
            </body>
        </html>
        """, status_code=400)
