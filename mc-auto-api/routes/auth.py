from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import RedirectResponse, JSONResponse
from authlib.integrations.starlette_client import OAuth
from starlette.config import Config
from minecraftautomatorapi import db_utils as du
import os
import dotenv
import logging
logger = logging.getLogger(__name__)

router = APIRouter()

dotenv.load_dotenv(".env")

config = Config()  # read config from .env file
GOOGLE_CLIENT_ID = config("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = config("GOOGLE_CLIENT_SECRET")
oauth = OAuth(config)
oauth.register(
    name='google',
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={
        'scope': 'openid email profile'
    }
)

@router.route("/api/v1/login")
async def login(request: Request):
    redirect_uri = request.url_for('auth')
    logging.info(f"Redirecting user to: {redirect_uri}")
    return await oauth.google.authorize_redirect(request, redirect_uri)

@router.route("/api/v1/auth")
async def auth(request: Request):
    token = await oauth.google.authorize_access_token(request)
    if not token or "access_token" not in token:
        raise HTTPException(status_code=401, detail="Invalid or missing access token from Google")
    user_id = du.create_user(token.get('userinfo').get('name'), token.get('userinfo').get('email'))
    user_auth_token = du.create_auth_token(user_id)
    response = {"Token": user_auth_token}
    return JSONResponse(content=response, status_code=200)
