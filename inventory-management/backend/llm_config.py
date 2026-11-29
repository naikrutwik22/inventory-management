"""Server-only LLM routing. Provider URLs are allowlisted, never user supplied."""
import os
from dataclasses import dataclass, field

NEMOTRON_MODEL = 'nvidia/nemotron-3-ultra-550b-a55b:free'


@dataclass(frozen=True)
class LLMConfig:
    provider: str
    label: str
    endpoint: str
    model: str
    key_variable: str
    key: str = field(repr=False)
    error: str = ''

    @property
    def configured(self):
        return bool(self.key) and not self.error

    @property
    def sharing(self):
        destination = 'OpenRouter and the AI service it uses' if self.provider == 'openrouter' else 'OpenAI'
        return ('Your questions and selected business information may be shared with '+destination+
                ' to prepare answers. Credentials and raw customer receipts are excluded.'+
                (' The current free NVIDIA service advises against sending private or confidential information.'
                 if self.provider == 'openrouter' and self.model.endswith(':free') else ''))


def llm_config():
    def env(name):return os.getenv(name,'').strip()
    legacy_key = env('OPENAI_API_KEY')
    provider = env('COPILOT_PROVIDER').lower()
    if not provider or provider == 'auto':
        provider = 'openrouter' if env('OPENROUTER_API_KEY') or legacy_key.startswith('sk-or-') else 'openai'
    if provider not in ['openai','openrouter']:
        return LLMConfig('unconfigured','Unconfigured','','','', '', 'Set COPILOT_PROVIDER to openai or openrouter in backend/.env.')
    common_model = env('COPILOT_MODEL')
    if provider == 'openrouter':
        # Compatibility for users who followed the earlier OpenAI-only setup:
        # an identifiable OpenRouter key must never be sent to OpenAI.
        key = env('OPENROUTER_API_KEY') or (legacy_key if legacy_key.startswith('sk-or-') else '')
        legacy_model = env('OPENAI_MODEL')
        model = common_model or env('OPENROUTER_MODEL') or (legacy_model if legacy_model.startswith('nvidia/') else NEMOTRON_MODEL)
        return LLMConfig(provider,'OpenRouter','https://openrouter.ai/api/v1/chat/completions',model,'OPENROUTER_API_KEY',key)
    error = 'This is an OpenRouter key. Set COPILOT_PROVIDER=openrouter and use OPENROUTER_API_KEY.' if legacy_key.startswith('sk-or-') else ''
    model = common_model or env('OPENAI_MODEL') or 'gpt-4.1-mini'
    if model.startswith('nvidia/'):
        error = 'Nemotron uses the OpenRouter setup. Set COPILOT_PROVIDER=openrouter and OPENROUTER_API_KEY.'
    return LLMConfig(provider,'OpenAI','https://api.openai.com/v1/chat/completions',model,'OPENAI_API_KEY',legacy_key,error)
