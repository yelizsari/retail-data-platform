select channel_code, channel_name, is_physical
from {{ ref('channels') }}
