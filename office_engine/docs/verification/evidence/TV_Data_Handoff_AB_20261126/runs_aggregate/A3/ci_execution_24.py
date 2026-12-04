for child in sheetxml:
    print(child.tag.split('}')[-1], child.attrib)
