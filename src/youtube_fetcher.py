import os
from datetime import datetime, timedelta, timezone

from googleapiclient.discovery import build
from youtube_transcript_api import YouTubeTranscriptApi


def _get_youtube_service() -> object:
    api_key = os.environ.get("YOUTUBE_API_KEY")
    if not api_key:
        raise ValueError("YOUTUBE_API_KEY not found in environment")
    return build("youtube", "v3", developerKey=api_key)


def _get_recent_uploads(service, channel_id: str, lookback_hours: int) -> list[dict]:
    """Get videos uploaded in the last `lookback_hours` from a channel."""
    # Get the uploads playlist ID
    channel_resp = service.channels().list(
        id=channel_id, part="contentDetails"
    ).execute()

    items = channel_resp.get("items", [])
    if not items:
        print(f"Channel {channel_id} not found.")
        return []

    uploads_playlist_id = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]

    # List recent uploads
    cutoff = datetime.now(timezone.utc) - timedelta(hours=lookback_hours)
    videos = []
    page_token = None

    while True:
        playlist_resp = service.playlistItems().list(
            playlistId=uploads_playlist_id,
            part="snippet",
            maxResults=10,
            pageToken=page_token,
        ).execute()

        for item in playlist_resp.get("items", []):
            snippet = item["snippet"]
            published = datetime.fromisoformat(
                snippet["publishedAt"].replace("Z", "+00:00")
            )
            if published >= cutoff:
                videos.append({
                    "video_id": snippet["resourceId"]["videoId"],
                    "title": snippet["title"],
                    "channel": snippet["channelTitle"],
                    "published": snippet["publishedAt"],
                    "description": snippet.get("description", ""),
                })
            else:
                # Playlist is chronological, stop once we pass the cutoff
                return videos

        page_token = playlist_resp.get("nextPageToken")
        if not page_token:
            break

    return videos


def _fetch_transcript(video_id: str) -> str:
    """Fetch transcript text for a video. Returns empty string if unavailable."""
    try:
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
        return " ".join(entry["text"] for entry in transcript_list)
    except Exception:
        return ""


def fetch_new_videos(config: dict) -> list[dict]:
    """Fetch new videos and their transcripts from configured YouTube channels."""
    channels = config["youtube"].get("channels", [])
    if not channels:
        print("No YouTube channels configured. Skipping.")
        return []

    lookback = config["youtube"].get("lookback_hours", 24)
    service = _get_youtube_service()

    items = []
    for ch in channels:
        channel_id = ch["id"]
        channel_name = ch.get("name", channel_id)

        videos = _get_recent_uploads(service, channel_id, lookback)
        for video in videos:
            transcript = _fetch_transcript(video["video_id"])
            body = transcript if transcript else (
                f"[Transcript not available]\n\n"
                f"Description:\n{video['description']}"
            )

            items.append({
                "source": "youtube",
                "title": video["title"],
                "author": channel_name,
                "date": video["published"],
                "body": body,
                "video_id": video["video_id"],
                "url": f"https://www.youtube.com/watch?v={video['video_id']}",
            })

    print(f"Fetched {len(items)} new video(s) from {len(channels)} channel(s).")
    return items
