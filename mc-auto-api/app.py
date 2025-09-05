from routes import actions, auth, create, delete
from fastapi import FastAPI
import dotenv
import os
import logging
from starlette.middleware.sessions import SessionMiddleware

logger = logging.getLogger(__name__)
logging.basicConfig(filename='./logs/mc-auto-api.log', level=logging.DEBUG)

app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key=os.getenv('secret_key'))
app.include_router(actions.router)
app.include_router(auth.router)
app.include_router(create.router)
app.include_router(delete.router)

dotenv.load_dotenv()

if not os.path.isdir('/app/'):
    os.mkdir('/app/', 700)
    if 'deployments' not in os.listdir('/app/'):
        logger.warning("No deployments directory found...")
        os.mkdir('/app/deployments', 700)
        logger.info("Created deployments directory")