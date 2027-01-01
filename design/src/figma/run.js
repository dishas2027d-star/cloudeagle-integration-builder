
connect().then(r => {
  console.log(r);
  figma.closePlugin(r.screens ? `${r.screens} screens and ${r.links} links are ready. Press Play to try it.` + (r.missing.length ? ` ${r.missing.length} not found, see the console.` : '') : 'No CloudEagle screens on this page. Import the design first, then run this again.');
}).catch(e => { console.error(e); figma.closePlugin('Something went wrong: ' + e.message); });
