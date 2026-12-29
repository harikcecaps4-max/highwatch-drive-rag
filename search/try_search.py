from search.store import search

for q in ["What is our refund policy?",
          "How many earned leaves does an intern get?",
          "What is the hotel limit for grade G7 in a Tier 2 city?",
          "What is the annual learning budget?",
          "What does SOP-SEC-014 cover?",
          "What is the CEO's salary?"]:
    print("\nQ:", q)
    for h in search(q, k=3):
        line = " ".join(h["text"].split())
        print(f"  {h['score']:.2f} {h['path']} p{h['page']}: {line[:90]}")
