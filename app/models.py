from pydantic import BaseModel, Field, validator
from typing import List, Union, Optional, Dict, Any
from enum import Enum
import time

class Provider(str, Enum):
    CHATGPT = "chatgpt"

class GenerateRequest(BaseModel):
    # Select which bot to use
    provider: Provider = Field(
        default=Provider.CHATGPT,
        description="The LLM provider to use (only chatgpt is supported)."
    )
    
    prompt: Union[str, List[str]] = Field(
        ..., 
        description="Send a string for a single prompt, or a list of strings for a chained conversation."
    )

class GenerateResponse(BaseModel):
    status: str
    provider: str
    mode: str
    result: Union[str, List[str]]

class GenericResponse(BaseModel):
    message: str

# --- OpenAI Compatible Models ---

class Message(BaseModel):
    role: str
    content: str
    name: Optional[str] = None

class ChatCompletionRequest(BaseModel):
    model: str = Field(..., description="ID of the model to use (e.g., gpt-4)")
    messages: List[Message]
    temperature: Optional[float] = 0.7
    stream: Optional[bool] = False
    
    # Optional OpenAI params (ignored but allowed for compatibility)
    max_tokens: Optional[int] = None
    top_p: Optional[float] = 1.0
    n: Optional[int] = 1
    stop: Optional[Union[str, List[str]]] = None
    presence_penalty: Optional[float] = 0.0
    frequency_penalty: Optional[float] = 0.0
    logit_bias: Optional[Dict[str, float]] = None
    user: Optional[str] = None

    # Optional override for provider
    provider: Optional[Provider] = Field(
        default=None, 
        description="Explicitly select the provider, overriding model-based inference."
    )

    class Config:
        extra = "ignore"

class Choice(BaseModel):
    index: int
    message: Message
    finish_reason: str = "stop"

class Usage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

class ChatCompletionResponse(BaseModel):
    id: str = Field(default_factory=lambda: f"chatcmpl-{int(time.time())}")
    object: str = "chat.completion"
    created: int = Field(default_factory=lambda: int(time.time()))
    model: str
    choices: List[Choice]
    usage: Usage = Field(default_factory=Usage)

class Model(BaseModel):
    id: str
    object: str = "model"
    created: int = Field(default_factory=lambda: int(time.time()))
    owned_by: str = "llm-session"

class ModelList(BaseModel):
    object: str = "list"
    data: List[Model]
