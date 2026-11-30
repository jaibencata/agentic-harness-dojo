/* This deck's own motion: custom steps for one slide, added to that slide's timelines.
   tls[0] plays when the slide arrives; tls[k] plays on click k, and asking for a tls[k] the slide doesn't have
   yet adds the clicks up to k. Add tweens with tls[k].from/to/fromTo/set, never a bare gsap.from or call(),
   so going back (and the tools' stills) can reverse and seek them. Example:

   DECK.hook('my-slide-id', ({ el, tls }) => {
     const dot = el.querySelector('.dot');
     tls[1].to(dot, { x: 400, duration: 0.8, ease: 'power2.inOut' });
   });

   A new animation word for data-anim (the engine adds what it returns to the element's step):
   MOTION.slam = el => gsap.from(el, { scale: 3, opacity: 0, duration: 0.5, ease: 'expo.out' });
*/
