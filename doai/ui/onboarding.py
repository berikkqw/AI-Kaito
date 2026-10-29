from ..config import Config
from .settings import SettingsForm


class OnboardingForm(SettingsForm):
    def __init__(self, config: Config, has_key: bool) -> None:
        super().__init__(config, has_key, onboarding=True)
