FROM python:3.13-slim

WORKDIR /app

# Les dépendances sont installées avant de copier le code pour profiter du cache Docker
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# Au démarrage : application des migrations, puis lancement de l'API.
# Le port est fourni par l'hébergeur (variable PORT, ex. Render), 8000 par défaut.
# En développement, docker-compose.yml surcharge cette commande pour ajouter --reload.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
