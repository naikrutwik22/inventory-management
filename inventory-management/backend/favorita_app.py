"""Local presentation sandbox and genuine-CSV explorer: uvicorn favorita_app:app --port 8001."""
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).with_name('.env'))
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from favorita_history_routes import create_history_router
from presentation_routes import create_presentation_router
app=FastAPI(title='Favorita Historical Data Explorer')
app.add_middleware(CORSMiddleware,allow_origins=['http://127.0.0.1:5500','http://localhost:5500'],allow_methods=['GET','POST','PUT','DELETE','OPTIONS'],allow_headers=['*'])
app.include_router(create_presentation_router())
app.include_router(create_history_router())
from demand_routes import create_demand_router
app.include_router(create_demand_router())
from fastapi.responses import Response
@app.get('/app-config.js',include_in_schema=False)
def config():
    return Response('window.VYAPAR_CONFIG={mode:"presentation",apiBase:location.origin};',media_type='application/javascript',headers={'Cache-Control':'no-store'})
app.mount('/',
StaticFiles(directory=Path(__file__).parent.parent/'frontend',html=True),name='frontend')
