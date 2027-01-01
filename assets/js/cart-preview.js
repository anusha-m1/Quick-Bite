let cartQueue = Promise.resolve();

document.querySelectorAll('.quantity-picker').forEach((form) => {
  form.addEventListener('submit', (event) => {
    if (!event.submitter) return;
    event.preventDefault();
    const delta = event.submitter.value;
    const data = new FormData(form);
    data.set('delta', delta);
    cartQueue = cartQueue.then(async () => {
      const response = await fetch(form.action, {
        method: 'POST', body: data, headers: {Accept: 'application/json'}
      });
      if (!response.ok) throw new Error('Could not update quantity');
      const result = await response.json();
      form.querySelector('.picker-quantity').textContent = result.quantity;
      form.querySelector('[value="-1"]').disabled = result.quantity === 0;
      form.querySelector('[value="1"]').disabled = result.quantity >= 99;
      document.getElementById('order-preview-content').innerHTML = result.html;
      const status = document.getElementById('cart-announcement');
      status.className = 'sr-only';
      status.textContent = result.name + ' quantity ' + result.quantity + '.';
    }).catch(() => {
      const status = document.getElementById('cart-announcement');
      status.className = 'cart-update-error';
      status.textContent = 'Could not update your order. Refresh the page to check it.';
    });
  });
});
