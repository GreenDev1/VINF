            "title": title_match.group(0).strip() if title_match else None,
            "artist": artist_match.group(0).strip() if artist_match else None,
            "infobox": infobox_match.group(0).strip() if infobox_match else None,
            "text": page_content,
        }