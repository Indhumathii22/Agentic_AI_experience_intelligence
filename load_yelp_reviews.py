import json
from memory_layer import memory

survey_id = "yelp_dataset_survey"

count = 0
max_reviews = 3500

print("Loading Yelp reviews...")

with open(r"C:\Users\A Indhumathi\OneDrive\Documents\AI-survey-intelligence\yelp_academic_dataset_review.json\yelp_academic_dataset_review.json", "r", encoding="utf-8") as f:

    for line in f:

        if count >= max_reviews:
            break

        review = json.loads(line)

        text = review.get("text", "")
        rating = review.get("stars", 3)

        # skip very short reviews
        if len(text) < 20:
            continue

        response = {
            "survey_id": survey_id,
            "answers": [
                {
                    "question_id": "q1",
                    "type": "rating",
                    "value": rating
                },
                {
                    "question_id": "q3",
                    "type": "text",
                    "value": text
                }
            ]
        }

        memory.store_response(response)

        count += 1

        if count % 500 == 0:
            print(f"{count} reviews loaded...")

print("Finished loading", count, "Yelp reviews.")