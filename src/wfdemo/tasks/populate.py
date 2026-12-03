import math
import random
from datetime import datetime, timedelta, timezone

from asgiref.sync import sync_to_async
from render_sdk import Workflows

from wfdemo.models import City, HourlyWeather

app = Workflows()
