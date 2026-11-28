FROM python:3.11

ENV PYTHONUNBUFFERED 1
ENV MOZ_HEADLESS=1

WORKDIR /app

COPY requirements.txt pyproject.toml /app/

RUN apt-get update \
    && apt-get install -y firefox-esr
RUN pip3 install -U pip
RUN pip3 install -r requirements.txt

COPY . .

ENV DJANGO_SETTINGS_MODULE "sunbottle.settings"

RUN mkdir -p /opt/sunbottle/data
RUN mkdir -p /opt/sunbottle/.wdm
RUN chown -R www-data:www-data /opt/sunbottle

# collectstatic needs some SECRET_KEY to load settings. Scope a placeholder to this step only,
# so the image never ships with a default key; the real one comes from the SECRET_KEY secret at runtime.
RUN SECRET_KEY="build-only-placeholder" python3 manage.py collectstatic --noinput

CMD uwsgi --ini sunbottle/interfaces/public/uwsgi.ini