"""Read and write accessory paint routes without depending on build recipes."""
import re,collections

def assignments(text):
    result = {}
    for block in re.findall(r'simple_paint_job_data:[^{]+\{([^}]+)\}',text):
        texture = re.search(r'paint_job_mask:\s*"/gtsr_solar/([^"]+)\.tobj"',block)[1]
        for ident in re.findall(r'acc_list\[\]:\s*"([^"]+)"',block):
            result[ident] = texture
    return result

def accessory_text(assignments):
    grouped=collections.defaultdict(list)
    for acc,texture in assignments.items():grouped[texture].append(acc)
    s='SiiNunit\n{\n'
    for i,(texture,accs) in enumerate(sorted(grouped.items())):
        s+=f'simple_paint_job_data: .ovr{i}\n{{\n paint_job_mask: "/gtsr_solar/{texture}.tobj"\n'
        for acc in sorted(accs):s+=f' acc_list[]: "{acc}"\n'
        s+='}\n'
    return s+'}\n'
