"""Import registry for all ORM models."""

from service_marketplace.modules.admin.persistence import models as admin_models  # noqa: F401
from service_marketplace.modules.audit.persistence import models as audit_models  # noqa: F401
from service_marketplace.modules.catalog.persistence import models as catalog_models  # noqa: F401
from service_marketplace.modules.dispatch.persistence import models as dispatch_models  # noqa: F401
from service_marketplace.modules.identity.persistence import models as identity_models  # noqa: F401
from service_marketplace.modules.masters.persistence import models as masters_models  # noqa: F401
from service_marketplace.modules.notifications.persistence import models as notifications_models  # noqa: F401
from service_marketplace.modules.orders.persistence import models as orders_models  # noqa: F401
from service_marketplace.modules.penalties.persistence import models as penalties_models  # noqa: F401
from service_marketplace.modules.reliability.persistence import models as reliability_models  # noqa: F401
from service_marketplace.modules.reviews.persistence import models as reviews_models  # noqa: F401
from service_marketplace.modules.telegram_gateway.persistence import models as telegram_gateway_models  # noqa: F401