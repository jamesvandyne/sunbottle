FROM python:3.15

ENV PYTHONUNBUFFERED 1
ENV MOZ_HEADLESS=1
# Where Selenium Manager keeps geckodriver.
ENV SE_CACHE_PATH /opt/sunbottle/.selenium

WORKDIR /app

COPY requirements.txt pyproject.toml /app/

RUN apt-get update \
    && apt-get install -y firefox-esr
RUN pip3 install -U pip
RUN pip3 install -r requirements.txt

# Start headless Firefox once so Selenium Manager downloads geckodriver into SE_CACHE_PATH at build
# time (instead of on the first scrape), and so a broken browser setup fails the build.
RUN python3 -c "from selenium import webdriver; webdriver.Firefox().quit()"

COPY . .

ENV DJANGO_SETTINGS_MODULE "sunbottle.settings"

RUN mkdir -p /opt/sunbottle/data
RUN chown -R www-data:www-data /opt/sunbottle

# collectstatic needs some SECRET_KEY to load settings. Scope a placeholder to this step only,
# so the image never ships with a default key; the real one comes from the SECRET_KEY secret at runtime.
RUN SECRET_KEY="build-only-placeholder" python3 manage.py collectstatic --noinput

CMD uwsgi --ini sunbottle/interfaces/public/uwsgi.ini
