// A plugin page read after its catalog snapshot's expiry (Astera PE-E part 2, the person's decision 3): the index it was
// built from is no longer good to install from, so the install steps go and a note says to check the catalog in Astera.
// With scripts off, the page still says when it was verified and until when.
(function () {
  var expires = Date.parse(document.documentElement.getAttribute('data-catalog-expires') || '');
  if (!(expires < Date.now())) return;
  document.querySelectorAll('[data-install-steps]').forEach(function (element) { element.hidden = true; });
  document.querySelectorAll('[data-stale-note]').forEach(function (element) { element.hidden = false; });
})();
