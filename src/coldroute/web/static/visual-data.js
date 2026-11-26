function drawProjectChart(target, points) {
    const dossier = named('div',undefined,'handoff-ribbon');
    for(const item of points.slice(0,10)) {
        const tag = named('mark',item.label);
        const citation = named('div',undefined,'handoff-citation');
        citation.append(tag,named('strong',item.value));
        dossier.append(citation);
    }
    target.append(dossier);
}
