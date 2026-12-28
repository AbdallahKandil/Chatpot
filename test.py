from google import genai

client = genai.Client()

interaction = client.interactions.create(
    model="gemini-helium",
    input="How does AI work?"
)
print(interaction.output_text)