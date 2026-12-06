FROM python:3.12-slim
RUN pip install --no-cache-dir ezdxf==1.4.3 numpy==2.2.6 Pillow==11.3.0
WORKDIR /app
COPY starter.dxf.gz target.png /app/input/
RUN gunzip /app/input/starter.dxf.gz && mkdir -p /app/output
