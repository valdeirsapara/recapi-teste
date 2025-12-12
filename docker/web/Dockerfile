FROM github.com/valdeirsapara/python:latest

COPY . /app/src/
WORKDIR /app/src/

RUN python manage.py collectstatic --noinput

EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
