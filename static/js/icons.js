/* TAARAA OS Lucide SVG Icon Helper (Local Bundle + Synchronous SVG Rendering) */
(function (global) {
  function escapeAttr(val) {
    return String(val == null ? '' : val)
      .replace(/&/g, '&amp;')
      .replace(/"/g, '&quot;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }

  function toPascalCase(name) {
    return String(name || '')
      .trim()
      .replace(/(^\w|-\w)/g, function (m) {
        return m.replace('-', '').toUpperCase();
      });
  }

  function getLucideIconNodes(name) {
    var icons = global.lucide && global.lucide.icons;
    if (!icons || !name) return null;
    var key = toPascalCase(name);
    return Array.isArray(icons[key]) ? icons[key] : null;
  }

  function renderSvgFromLucide(name, size, cls, extraStyle) {
    var nodes = getLucideIconNodes(name);
    if (!nodes) return '';
    var sz = Number(size) || 16;
    var safeName = escapeAttr(name);
    var c = cls ? ' ' + escapeAttr(cls) : '';
    var styleStr =
      'width:' +
      sz +
      'px;height:' +
      sz +
      'px;display:inline-block;vertical-align:middle;flex-shrink:0' +
      (extraStyle ? ';' + escapeAttr(extraStyle) : '');

    var childrenHtml = nodes
      .map(function (entry) {
        if (!Array.isArray(entry) || !entry[0]) return '';
        var tag = escapeAttr(entry[0]);
        var attrs = entry[1] || {};
        var attrStr = Object.keys(attrs)
          .map(function (k) {
            return ' ' + escapeAttr(k) + '="' + escapeAttr(attrs[k]) + '"';
          })
          .join('');
        return '<' + tag + attrStr + '></' + tag + '>';
      })
      .join('');

    return (
      '<svg xmlns="http://www.w3.org/2000/svg" width="' +
      sz +
      '" height="' +
      sz +
      '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" data-lucide="' +
      safeName +
      '" class="lucide lucide-' +
      safeName +
      ' lucide-icon' +
      c +
      '" aria-hidden="true" style="' +
      styleStr +
      '">' +
      childrenHtml +
      '</svg>'
    );
  }

  function icon(name, size, cls) {
    var sz = Number(size) || 16;
    var svg = renderSvgFromLucide(name, sz, cls, '');
    if (svg) return svg;
    var safeName = escapeAttr(name);
    var c = cls ? ' ' + escapeAttr(cls) : '';
    return (
      '<i data-lucide="' +
      safeName +
      '" class="lucide-icon' +
      c +
      '" style="width:' +
      sz +
      'px;height:' +
      sz +
      'px;display:inline-block;vertical-align:middle;flex-shrink:0"></i>'
    );
  }

  function sectionIcon(name, theme, size, extraCls) {
    var t = escapeAttr(theme || 'blue');
    var ex = extraCls ? ' ' + escapeAttr(extraCls) : '';
    return '<span class="sec-icon-chip theme-' + t + ex + '">' + icon(name, size || 15) + '</span>';
  }

  function replaceUnconvertedIcons(targetRoot) {
    if (!targetRoot || typeof targetRoot.querySelectorAll !== 'function') return;
    var left = targetRoot.querySelectorAll('i[data-lucide]');
    for (var idx = 0; idx < left.length; idx++) {
      var el = left[idx];
      var name = el.getAttribute('data-lucide');
      if (!name) continue;
      var styleAttr = el.getAttribute('style') || '';
      var wMatch = styleAttr.match(/width\s*:\s*(\d+)/i);
      var sz = wMatch ? Number(wMatch[1]) : 16;
      var cls = (el.getAttribute('class') || '').replace(/\blucide-icon\b/g, '').trim();
      var svgHtml = renderSvgFromLucide(name, sz, cls, styleAttr);
      if (!svgHtml) continue;
      var tpl = document.createElement('div');
      tpl.innerHTML = svgHtml;
      if (tpl.firstElementChild && el.parentNode) {
        el.parentNode.replaceChild(tpl.firstElementChild, el);
      }
    }
  }

  function refreshIcons(root) {
    var hasEl = typeof Element !== 'undefined';
    var hasDoc = typeof Document !== 'undefined';
    var targetRoot =
      root && ((hasEl && root instanceof Element) || (hasDoc && root instanceof Document))
        ? root
        : typeof document !== 'undefined'
          ? document
          : null;
    if (!targetRoot) return;

    try {
      if (global.lucide && typeof global.lucide.createIcons === 'function' && global.lucide.icons) {
        global.lucide.createIcons({ icons: global.lucide.icons, root: targetRoot });
      }
    } catch (e) {
      // Fallback below handles any unconverted [data-lucide] nodes
    }
    try {
      replaceUnconvertedIcons(targetRoot);
    } catch (e2) {
      // Ignore fallback glitches
    }
  }

  global.icon = icon;
  global.sectionIcon = sectionIcon;
  global.refreshIcons = refreshIcons;

  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', function () {
        refreshIcons(document.body);
      });
    } else {
      refreshIcons(document.body);
    }
  }
})(window);
