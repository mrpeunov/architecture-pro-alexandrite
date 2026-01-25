# Jaeger в Minikube с сервисами

## Описание
Развертывание Jaeger в Minikube с двумя сервисами, которые:
1. Взаимодействуют между собой
2. Отправляют трейсы в Jaeger

## Требования
- Minikube
- kubectl
- Docker

## Установка

### 1. Запуск Minikube 
```bash
minikube start --addons=ingress 
```
Ingress нужен для вызовов

### 2. Установка cert-manager
```bash
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.3/cert-manager.yaml
```

### 3. Развертывание Jaeger
```bash
kubectl create namespace observability
kubectl create -f https://github.com/jaegertracing/jaeger-operator/releases/download/v1.51.0/jaeger-operator.yaml -n observability
kubectl apply -f k8s/jaeger-instance.yaml
```

### 4. Сборка и деплой сервисов
```bash
# Сборка образов
minikube image build -t mes-api:latest services/mes-api/
minikube image build -t shop-api:latest services/shop-api/

# Развертывание
kubectl apply -f k8s/services.yaml
```

## Проверка работы

### 1. Проверка статуса сервисов
В отдельных терминалах:
```bash
kubectl port-forward svc/mes-api 8000:8000
kubectl port-forward svc/shop-api 8001:8001
```
Это даст доступ к API подов.


### 2. Доступ к Jaeger UI
В отдельном терминале:
```bash
kubectl port-forward svc/simplest-query 16686:16686
kubectl port-forward svc/mes-api 8000:8000
kubectl port-forward svc/shop-api 8001:8001
```

Тестирование через curl:
```bash
# Тест mes-api напрямую
curl -X POST http://localhost:8000/product/price \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "polygon_number": 5}'

# Тест shop-api (который вызывает mes-api)
curl -X POST http://localhost:8001/order \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "polygon_number": 5}'
```

### 4. Просмотр трейсов в Jaeger UI

1. Откройте http://localhost:16686
2. Выберите сервис из списка:
   - `mes-api` - для прямых вызовов mes-api
   - `shop-api` - для вызовов shop-api (будет включать трейсы из mes-api)
3. Нажмите "Find Traces"
4. Вы должны увидеть распределенные трейсы, показывающие:
   - HTTP запрос к shop-api
   - HTTP запрос от shop-api к mes-api
   - Время выполнения каждого шага
