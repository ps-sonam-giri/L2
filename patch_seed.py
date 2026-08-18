import sys

def patch_seed():
    with open('seed_universities.py', 'r', encoding='utf-8') as f:
        seed_lines = f.readlines()
        
    with open('temp_seed.py', 'r', encoding='utf-8') as f:
        temp_lines = f.readlines()
        
    # Extract missing data from temp_seed (lines 163 to 299)
    missing_data = temp_lines[163:300]
    
    # Find insertion point in seed_universities.py
    insert_idx = -1
    for i, line in enumerate(seed_lines):
        if line.startswith('GLOBAL_UNIVERSITIES = ['):
            insert_idx = i
            break
            
    if insert_idx == -1:
        print("Could not find GLOBAL_UNIVERSITIES in seed_universities.py")
        return
        
    # Insert missing data
    new_seed_lines = seed_lines[:insert_idx] + missing_data + seed_lines[insert_idx:]
    
    # Now replace all_groups definition
    all_groups_start = -1
    for i, line in enumerate(new_seed_lines):
        if line.startswith('all_groups = ['):
            all_groups_start = i
            break
            
    if all_groups_start != -1:
        # Find end of all_groups
        all_groups_end = -1
        for i in range(all_groups_start, len(new_seed_lines)):
            if new_seed_lines[i].startswith(']'):
                all_groups_end = i
                break
                
        if all_groups_end != -1:
            # Replace the block
            new_all_groups = [
                'all_groups = [\n',
                '    (UNIVERSITIES, None),\n',
                '    (UK_UNIVERSITIES, None),\n',
                '    (CANADA_UNIVERSITIES, None),\n',
                '    (AUS_UNIVERSITIES, None),\n',
                '    (GER_UNIVERSITIES, None),\n',
                '    (OTHER_UNIVERSITIES, None),\n',
                '    (GLOBAL_UNIVERSITIES, None),\n',
                ']\n'
            ]
            new_seed_lines = new_seed_lines[:all_groups_start] + new_all_groups + new_seed_lines[all_groups_end + 1:]
            
    with open('seed_universities.py', 'w', encoding='utf-8') as f:
        f.writelines(new_seed_lines)
        
    print("Successfully patched seed_universities.py")

if __name__ == '__main__':
    patch_seed()
