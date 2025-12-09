import logging
import asyncio
import uuid
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, status
from app.models import (
    GenerateRequest, GenerateResponse, GenericResponse, Provider,
    ChatCompletionRequest, ChatCompletionResponse, Choice, Message, Usage,
    Model, ModelList
)
from app.session_manager import SessionManager

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("LLM-API")

# Initialize Singleton Manager
manager = SessionManager()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Executes on Container Startup.
    Triggers login sequence.
    """
    logger.info("--- SERVICE STARTING ---")
    
    # Run the startup
    await manager.start_providers()
    
    yield
    
    logger.info("--- SERVICE SHUTTING DOWN ---")

app = FastAPI(title="LLM Session Service", lifespan=lifespan)

@app.get("/health")
def health_check():
    """
    Returns the status of the service and the provider.
    """
    # Build a status report for each worker
    providers_status = {
        name: worker.status 
        for name, worker in manager.workers.items()
    }
    
    # Determine overall status (ok if at least one is READY, or just 'ok' as service is running)
    return {
        "status": "ok", 
        "providers": providers_status
    }

@app.post("/generate", response_model=GenerateResponse)
async def generate_content(payload: GenerateRequest):
    try:
        provider_key = payload.provider.value
        logger.info(f"Request: {provider_key}")
        
        response = await manager.generate(provider_key, payload.prompt)
        
        return GenerateResponse(
            provider=provider_key, 
            status=response["status"],
            mode=response["mode"],
            result=response["result"]
        )

    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"Request Failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail=f"Automation failed: {str(e)}"
        )

@app.delete("/session/{provider}", response_model=GenericResponse)
async def delete_session(provider: Provider):
    """
    Closes the specific provider's browser.
    """
    try:
        await manager.reset_provider(provider.value)
        return GenericResponse(message=f"{provider.value} browser closed.")
            
    except Exception as e:
        logger.error(f"Failed to close session: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# --- OpenAI Compatible Endpoint ---

def map_model_to_provider(model_name: str) -> str:
    """Maps OpenAI/Generic model names to internal providers."""
    # Since we only support ChatGPT now, we always return it.
    return Provider.CHATGPT.value

@app.get("/v1/models", response_model=ModelList)
async def list_models():
    """
    List available models.
    """
    return ModelList(data=[
        Model(id="gpt-4"),
        Model(id="gpt-3.5-turbo"),
        Model(id="o1-preview"),
        Model(id="o1-mini"),
    ])

@app.post("/v1/chat/completions", response_model=ChatCompletionResponse)
async def openai_chat_completions(request: ChatCompletionRequest):
    """
    OpenAI-compatible endpoint for chat completions.
    Allows explicit provider selection via 'provider' field, or infers from 'model'.
    """
    try:
        # 1. Determine provider (Explicit > Inferred)
        if request.provider:
            provider_key = request.provider.value
            logger.info(f"OpenAI Request (Explicit): {request.model} -> {provider_key}")
        else:
            provider_key = map_model_to_provider(request.model)
            logger.info(f"OpenAI Request (Inferred): {request.model} -> {provider_key}")

        # 2. Extract prompt from messages
        # Simple strategy: Take the content of the last message from 'user'
        last_user_message = next(
            (m.content for m in reversed(request.messages) if m.role == "user"), 
            None
        )

        if not last_user_message:
            raise HTTPException(status_code=400, detail="No user message found in conversation.")

        # 3. Call internal manager
        # Note: We are not supporting 'stream=True' yet in the internal manager
        response = await manager.generate(provider_key, last_user_message)
        
        content_result = response["result"]
        # Handle list result (chain mode) by joining or taking last
        if isinstance(content_result, list):
            content_result = "\n".join(content_result)

        # 4. Construct OpenAI Response
        return ChatCompletionResponse(
            id=f"chatcmpl-{uuid.uuid4()}",
            created=int(time.time()),
            model=request.model,
            choices=[
                Choice(
                    index=0,
                    message=Message(role="assistant", content=content_result),
                    finish_reason="stop"
                )
            ]
        )

    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"OpenAI Request Failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail=f"Internal Error: {str(e)}"
        )