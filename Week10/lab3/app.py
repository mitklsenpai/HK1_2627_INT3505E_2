from prometheus_flask_exporter import PrometheusMetrics

from Week10.lab1.app import create_app


app = create_app()
metrics = PrometheusMetrics(app, group_by="endpoint", excluded_paths=["/metrics"])
