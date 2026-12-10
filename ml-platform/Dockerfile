FROM pytorch/pytorch:2.5.1-cuda12.1-cudnn9-runtime

WORKDIR /ml

RUN apt-get update && apt-get install -y \
    git \
    gcc \
    g++ \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --upgrade pip

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p datasets
RUN mkdir -p exported_models
RUN mkdir -p logs

CMD ["bash"]