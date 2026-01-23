import os
import torch
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    TrainingArguments,
    TrainerCallback
)
from peft import LoraConfig, get_peft_model, PeftModel
from trl import SFTTrainer
from datasets import Dataset

# Use a public quantized model to avoid token issues and OOM
MODEL_ID = "unsloth/llama-3-8b-bnb-4bit"

class LLMService:
    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.is_loaded = False

    def load_model(self):
        if self.is_loaded:
            return

        print(f"Loading LLM: {MODEL_ID}...")
        try:
            bnb_config = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_compute_dtype=torch.float16,
            )

            self.tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
            self.tokenizer.pad_token = self.tokenizer.eos_token
            
            # Fix for Llama 3 tokenizer issues
            self.tokenizer.padding_side = "right" 

            self.model = AutoModelForCausalLM.from_pretrained(
                MODEL_ID,
                quantization_config=bnb_config,
                device_map="auto", # Requires accelerate
                trust_remote_code=True
            )
            self.is_loaded = True
            print("LLM Loaded successfully.")
        except Exception as e:
            print(f"Failed to load LLM: {e}")
            raise e

    def generate_response(self, prompt: str, max_new_tokens: int = 512):
        if not self.is_loaded:
            self.load_model()

        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
        
        # Generate
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs, 
                max_new_tokens=max_new_tokens,
                do_sample=True,
                temperature=0.7,
                top_p=0.9,
                pad_token_id=self.tokenizer.eos_token_id
            )
        
        # Decode
        full_response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        # Extract only the newly generated part (naive approach)
        # Ideally, we cut off the prompt.
        # Since input is part of output, we can slice.
        response_text = full_response[len(prompt):].strip()
        return response_text

    def generate_description(self, memories: list[str]) -> str:
        if not self.is_loaded:
            self.load_model()
            
        # Create a sample of memories (first 10 or so to get a vibe)
        sample = "\n".join([m[:200] for m in memories[:10]]) # Truncate each memory to 200 chars
        prompt = f"Below are some memories/chat logs from a digital persona. Analyze them and write a one-sentence description of their personality.\n\nMemories:\n{sample}\n\nOne-sentence personality description:"
        
        return self.generate_response(prompt, max_new_tokens=60)

    def fine_tune(self, training_data: list[dict], output_dir: str = "/app/engrams/latest", progress_callback=None):
        """
        Runs SFT (Supervised Fine-Tuning) using LoRA.
        training_data: list of dicts with 'text' field formatted for the model.
        progress_callback: Optional callable(percent: float, message: str)
        """
        if progress_callback:
            progress_callback(0, "Initializing model...")

        print("Starting Fine-tuning...")
        if not self.is_loaded:
            self.load_model()

        # Prepare Dataset
        dataset = Dataset.from_list(training_data)
        
        # Custom Callback for Progress
        class ProgressUpdateCallback(TrainerCallback):
            def on_log(self, args, state, control, logs=None, **kwargs):
                if progress_callback and state.max_steps > 0:
                    percent = (state.global_step / state.max_steps) * 100
                    # Ensure we don't exceed 99% until actually done
                    percent = min(99, percent)
                    progress_callback(percent, f"Training: Step {state.global_step}/{state.max_steps} Loss: {logs.get('loss', 'N/A')}")

        # LoRA Config
        peft_config = LoraConfig(
            lora_alpha=16,
            lora_dropout=0.1,
            r=16,
            bias="none",
            task_type="CAUSAL_LM",
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj"] # Target attention layers
        )

        training_args = TrainingArguments(
            output_dir=output_dir,
            num_train_epochs=1,
            per_device_train_batch_size=2, # Low batch size for 4bit
            gradient_accumulation_steps=4,
            learning_rate=2e-4,
            fp16=True,
            logging_steps=10,
            save_strategy="no", # Save at end
            optim="paged_adamw_8bit" # Memory efficient optimizer
        )

        trainer = SFTTrainer(
            model=self.model,
            train_dataset=dataset,
            peft_config=peft_config,
            dataset_text_field="text",
            max_seq_length=1024,
            tokenizer=self.tokenizer,
            args=training_args,
            callbacks=[ProgressUpdateCallback()] if progress_callback else []
        )

        trainer.train()
        
        if progress_callback:
            progress_callback(99, "Saving adapter...")

        # Save the adapter
        trainer.model.save_pretrained(output_dir)
        print(f"Training complete. Adapter saved to {output_dir}")
        return output_dir

# Singleton instance
llm_service = LLMService()
