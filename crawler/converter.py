import json
import os

def convert_json_to_txt(input_file, output_file):
    if not os.path.exists(input_file):
        print(f"Error: File {input_file} not found.")
        return

    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        with open(output_file, 'w', encoding='utf-8') as f_out:
            
            for entry in data:
                meta = entry.get('metadata', {})
                title = meta.get('title', 'Fără Titlu')
                url = meta.get('url', 'N/A')
                date = meta.get('date_scraped', 'N/A')

                f_out.write(f"##### {title} #####\n")
                
                f_out.write(f"Sursa: {url}\n")
                f_out.write(f"Data accesării: {date}\n")
                f_out.write("\n")

                content_list = entry.get('text', [])
                
                for block in content_list:
                    block_type = block.get('type')
                    content = block.get('content', '')

                    if block_type == 'heading':
                        f_out.write(f"\n----- {content} -----\n")
                    
                    elif block_type == 'paragraph':
                        if content:
                            f_out.write(f"{content}\n")
                    
                    elif block_type == 'list':
                        items = block.get('items', [])
                        for item in items:
                            f_out.write(f"- {item}\n")
                        f_out.write("\n")

                f_out.write("\n" + "="*40 + "\n\n")

        print(f"Success! Data is stored in '{output_file}'.")

    except json.JSONDecodeError:
        print("Error: json file is not a valid format")
    except Exception as e:
        print(f"Unexpected error: {e}")

if __name__ == "__main__":
    input_name = 'output.json'
    output_name = 'context_fmi.txt'
    
    convert_json_to_txt(input_name, output_name)