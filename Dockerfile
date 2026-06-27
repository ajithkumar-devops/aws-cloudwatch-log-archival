FROM python:3.9

COPY . /app

WORKDIR /app

USER root

RUN pip install --progress-bar off --upgrade pip

RUN pip install --progress-bar off -r requirements.txt

RUN python3 --version

RUN aws --version

RUN chmod 755 runme.sh

CMD ["bash","./runme.sh"]
