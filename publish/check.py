import pandas as pd
from reference_labels import build

def main():
    ref=build(); out=pd.read_csv("output.csv"); merged=out.merge(ref,on="message_id",suffixes=("_workflow","_reference")); agree=(merged.intent_workflow==merged.intent_reference)
    print(f"Agreement: {agree.mean()*100:.2f}% ({agree.sum()}/{len(agree)})")
    for _,r in merged[~agree].iterrows(): print(f"{r.message_id}: workflow={r.intent_workflow} reference={r.intent_reference} | {r.message}")
if __name__ == "__main__": main()
