// Demo videos (ADR 0009), progressive enhancement of the facade in site/_macros.html: the page ships a poster, a play
// button and an inert <template> with the <video>. Nothing of the video is fetched until it is cloned in here: on the
// play button or, when the visitor has not asked for reduced motion, when a quarter of the demo is in view (it pauses when it
// leaves the view; only the hero loops). Small screens get the 720 px sources. The poster keeps the frame's size.
// Light variants (#313): the template lists the sources and captions of the dark and, when there is one, the Light
// recording (data-theme). The one of the visitor's colour scheme is kept before any source is attached, so the other is
// never fetched; if the scheme changes while the page is open, a mounted video is rebuilt with the other recording at
// the same time and play state. The poster <picture> follows the scheme by itself (media attribute).
(function () {
  "use strict";
  var figures = document.querySelectorAll("figure[data-demo]");
  if (!figures.length) {
    return;
  }
  var still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var width = window.matchMedia("(max-width: 720px)").matches ? "720" : "1280";
  var dark = window.matchMedia("(prefers-color-scheme: dark)");

  // "dark" or "light": the visitor's scheme, or "dark" when the demo has no Light recording (then every source is dark)
  function themeOf(video) {
    var want = dark.matches ? "dark" : "light";
    return video.querySelector('source[data-theme="' + want + '"]') ? want : "dark";
  }

  function build(fig) {
    var frame = fig.querySelector(".demo-frame");
    var video = frame.querySelector("template").content.firstElementChild.cloneNode(true);
    var theme = themeOf(video);
    Array.prototype.forEach.call(video.querySelectorAll("source, track"), function (s) {
      if (s.getAttribute("data-theme") !== theme || (s.localName === "source" && s.getAttribute("data-width") !== width)) {
        s.remove();
      }
    });
    return video;
  }

  function mount(fig) {
    if (fig.demo) {
      return fig.demo;
    }
    var frame = fig.querySelector(".demo-frame");
    var video = build(fig);
    if (still) {
      video.removeAttribute("loop");
    }
    video.addEventListener("pause", function () {
      if (fig.demo !== video) {
        return; // replaced by the other recording
      }
      fig.held = !fig.away && !video.ended; // paused by the visitor: scrolling must not restart it
    });
    video.addEventListener("play", function () {
      fig.held = false;
    });
    frame.querySelector(".demo-play").hidden = true;
    frame.appendChild(video);
    fig.demo = video;
    return video;
  }

  function play(fig) {
    var promise = mount(fig).play();
    if (promise && promise.catch) {
      promise.catch(function () {}); // blocked or failed: the controls are there
    }
  }

  Array.prototype.forEach.call(figures, function (fig) {
    var button = fig.querySelector(".demo-play");
    button.hidden = false;
    button.addEventListener("click", function () {
      play(fig);
      fig.demo.focus();
    });
  });

  function restyle() {
    // the colour scheme changed: swap a mounted video for the other recording, same time, same play state
    Array.prototype.forEach.call(figures, function (fig) {
      var old = fig.demo;
      if (!old) {
        return;
      }
      var next = build(fig);
      if (next.querySelector("source").getAttribute("data-theme") === old.querySelector("source").getAttribute("data-theme")) {
        return; // no Light recording: nothing to swap
      }
      var time = old.currentTime;
      var running = !old.paused && !old.ended;
      fig.demo = null;
      old.pause();
      var video = mount(fig);
      old.parentNode.replaceChild(video, old);
      video.addEventListener("loadedmetadata", function () {
        video.currentTime = Math.min(time, video.duration || time);
        if (running) {
          play(fig);
        }
      });
      video.preload = "metadata"; // the visitor had the demo going: the new clip may fetch what it needs to seek
      video.load();
    });
  }
  if (dark.addEventListener) {
    dark.addEventListener("change", restyle);
  }

  if (still || !("IntersectionObserver" in window)) {
    return;
  }
  function watch() {
    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          var fig = entry.target.parentNode; // the frame is observed, not the steps below it
          fig.away = !entry.isIntersecting;
          if (entry.isIntersecting && !fig.held && !(fig.demo && fig.demo.ended)) {
            play(fig);
          } else if (!entry.isIntersecting && fig.demo) {
            fig.demo.pause();
          }
        });
      },
      { threshold: 0.25 }
    );
    Array.prototype.forEach.call(figures, function (fig) {
      observer.observe(fig.querySelector(".demo-frame"));
    });
  }
  // after the page has loaded, so the video never competes with the poster, the CSS or the rest of the page
  if (document.readyState === "complete") {
    watch();
  } else {
    window.addEventListener("load", watch);
  }
})();
