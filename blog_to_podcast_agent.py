import os

# using agno framework for the agent and tools
from agno.agent import Agent     # agent creation
from agno.run.agent import RunOutput, RunStatus   # agent running and status
from agno.models.openai import OpenAIChat

from agno.tools.firecrawl import FirecrawlTools   # firecrawl - tool for scraping the blog
from elevenlabs import ElevenLabs                 # elevenlabs - tool for generating the audio podcast
import streamlit as st                            # streamlit for the UI

# Streamlit Setup
st.set_page_config(page_title="📰 ➡️ 🎙️ Blog to Podcast", page_icon="🎙️")
st.title("📰 ➡️ 🎙️ Blog to Podcast Agent")

# API Keys .. giving the user the ability to input their own API keys at runtime (in a sidebar)
st.sidebar.header("🔑 API Keys")
openai_key = st.sidebar.text_input("OpenAI API Key", type="password")
elevenlabs_key = st.sidebar.text_input("ElevenLabs API Key", type="password")
firecrawl_key = st.sidebar.text_input("Firecrawl API Key", type="password")

# Blog URL Input
url = st.text_input("Enter Blog URL:", "")

# Generate Button
if st.button("🎙️ Generate Podcast", disabled=not all([openai_key, elevenlabs_key, firecrawl_key])): # disabled(i.e., button grayed out) if any of the API keys are not provided
    if not url.strip(): # if the blog URL is not provided, show a warning
        st.warning("Please enter a blog URL")
    else:
        with st.spinner("Scraping blog and generating podcast..."): # show a spinner while the blog is being scraped and the podcast is being generated
            try:
                # Set API keys
                os.environ["OPENAI_API_KEY"] = openai_key
                os.environ["FIRECRAWL_API_KEY"] = firecrawl_key
                     ## adding the API keys to the environment variables.. the read happens inside the constructors of the tools

                # Create agent for scraping and summarization
                agent = Agent(
                    name="Blog Summarizer",
                    model=OpenAIChat(id="gpt-4o"),
                    tools=[FirecrawlTools()],
                    instructions=[
                        "Scrape the blog URL and create a concise, engaging summary (max 2000 characters) suitable for a podcast.",
                        "The summary should be conversational and capture the main points.",
                        "Return only the spoken podcast script as plain text.",
                    ],
                )

                # Get summary
                response: RunOutput = agent.run(f"Scrape and summarize this blog for a podcast: {url}") # response is RunOutput object and we're sending a user message along with the URL to the agent
                summary = response.content if isinstance(getattr(response, "content", None), str) else "" # getattr(response, "content", None) reads content. If that attribute is missing, it uses None instead of raising AttributeError. isinstance(..., str) is true only when that value is a real string.

                # Treat model/provider failures as errors — don't TTS the error string
                if getattr(response, "status", None) == RunStatus.error or not summary.strip():
                    st.error(summary.strip() or "Failed to generate summary")
                else:
                    client = ElevenLabs(api_key=elevenlabs_key)
                    audio_generator = client.text_to_speech.convert(
                        text=summary,
                        voice_id="JBFqnCBsd6RMkjVDRZzb", #hardcoding the voice id for now, but we can add a dropdown to select the voice later
                        model_id="eleven_multilingual_v2",
                    )
                    
                    # Converting the text to speech
                    audio_chunks = [] # list to store the audio chunks
                    for chunk in audio_generator: # iterate over the audio generator and append the chunks to the list why? because the audio generator yields chunks of audio one by one
                        if chunk:
                            audio_chunks.append(chunk)
                    audio_bytes = b"".join(audio_chunks) # joini the chunks to get the final audio bytes 

                    st.success("Podcast generated! 🎧")
                    st.audio(audio_bytes, format="audio/mp3")

                    st.download_button(
                        "Download Podcast",
                        audio_bytes,
                        "podcast.mp3",
                        "audio/mp3",
                    )
                    
                    # expander to show the podcast summary
                    with st.expander("📄 Podcast Summary", expanded=True):
                        st.text(summary)

            except Exception as e:
                st.error(f"Error: {e}")
