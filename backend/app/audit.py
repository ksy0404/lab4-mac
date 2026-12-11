import json
import logging
from datetime import datetime, timezone


class JsonFormatter(logging.Formatter):
    def format(self, record):
        data = {'timestamp': datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
                'level': record.levelname, 'event': record.getMessage()}
        data.update(getattr(record, 'audit_fields', {}))
        return json.dumps(data, ensure_ascii=False)


logger = logging.getLogger('lab4.audit')
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
logger.setLevel(logging.INFO)
logger.propagate = False


def audit(event, *, error=False, **fields):
    logger.log(logging.ERROR if error else logging.INFO, event, extra={'audit_fields': fields})
