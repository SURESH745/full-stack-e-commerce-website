$(function(){
  // Add to cart
  $(document).on('click', '#add-to-cart', function(e){
    e.preventDefault();
    const id = $('#product-id').val();
    const qty = $('#quantity').val() || 1;
    $.post(`/cart/add/${id}/`, {quantity: qty}, function(data){
      if(data.success){
        toast('Added to cart', 'success');
        $('.cart-count').text((+$('.cart-count').text() || 0) + (+qty));
      } else {
        toast('Could not add to cart', 'error');
      }
    });
  });

  // Update quantity
  $('.update-qty').on('submit', function(e){
    e.preventDefault();
    const id = $(this).data('id');
    const qty = $(this).find('input[name=quantity]').val();
    const csrf = $(this).find('input[name=csrfmiddlewaretoken]').val();
    $.post(`/cart/update/${id}/`, {quantity: qty, csrfmiddlewaretoken: csrf}, function(data){
      if(data.success) location.reload();
    });
  });

  $('.remove-item').on('click', function(){
    const id = $(this).data('id');
    $.get(`/cart/remove/${id}/`, function(data){ if(data.success) location.reload(); });
  });

  function toast(msg, type='info'){
    const el = $(`<div class="toast toast-${type}">${msg}</div>`).appendTo('body');
    setTimeout(()=>el.fadeOut(300,function(){el.remove()}),2500);
  }

  // CSRF setup for AJAX (jQuery)
  function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
      const cookies = document.cookie.split(';');
      for (let i = 0; i < cookies.length; i++) {
        const cookie = cookies[i].trim();
        if (cookie.substring(0, name.length + 1) === (name + '=')) {
          cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
          break;
        }
      }
    }
    return cookieValue;
  }
  const csrftoken = getCookie('csrftoken');
  $.ajaxSetup({headers: {'X-CSRFToken': csrftoken}});

  // Category filtering (client-side)
  $('.cat-btn').on('click', function(){
    const cat = $(this).data('category');
    if(cat === 'all'){
      $('.product-card').show();
    } else {
      $('.product-card').each(function(){
        const c = $(this).data('category');
        if(c === cat) $(this).show(); else $(this).hide();
      });
    }
    $('.cat-btn').removeClass('active');
    $(this).addClass('active');
  });

  // Product gallery thumbnail switch
  $(document).on('click', '.thumbnails .thumb', function(){
    const src = $(this).data('src');
    $('#main-image').attr('src', src);
  });

  // Lightbox: open on main image click
  $(document).on('click', '#main-image', function(){
    const src = $(this).attr('src') || $(this).data('src');
    if(!src) return;
    let $lb = $('#lightbox');
    if(!$lb.length){
      $lb = $(`<div id="lightbox" class="lightbox" role="dialog" aria-modal="true"><button class="lightbox-close" id="lightbox-close">×</button><img src="${src}" alt="zoomed image"></div>`).appendTo('body');
    } else {
      $lb.find('img').attr('src', src);
    }
    $lb.addClass('show');
  });
  $(document).on('click', '#lightbox, #lightbox-close', function(e){
    if(e.target.id === 'lightbox' || e.target.id === 'lightbox-close') $('#lightbox').removeClass('show');
  });
  $(document).on('keydown', function(e){ if(e.key === 'Escape') $('#lightbox').removeClass('show'); });

  // Remove skeleton when images load
  $(document).on('load', 'img', function(){
    const $card = $(this).closest('.product-card');
    if($card.hasClass('skeleton-card')) $card.removeClass('skeleton-card');
  });

  // Lazy-load images using IntersectionObserver
  function initLazy(){
    const lazyImages = [].slice.call(document.querySelectorAll('img[data-src]'));
    if('IntersectionObserver' in window){
      let lazyObserver = new IntersectionObserver(function(entries, observer){
        entries.forEach(function(entry){
          if(entry.isIntersecting){
            const img = entry.target;
            img.src = img.dataset.src;
            img.removeAttribute('data-src');
            img.classList.remove('lazy');
            lazyObserver.unobserve(img);
          }
        });
      });
      lazyImages.forEach(function(img){ lazyObserver.observe(img); });
    } else {
      // fallback: load all
      lazyImages.forEach(function(img){ img.src = img.dataset.src; img.removeAttribute('data-src'); });
    }
  }
  initLazy();

  // Cart drawer open/close and load
  $('#open-cart').on('click', function(e){
    e.preventDefault();
    $('#cart-drawer').addClass('show');
    $('#cart-drawer').show();
    $('#open-cart').attr('aria-expanded','true');
    // load cart page and extract cart content
    $.get('/cart/', function(html){
      // put the returned HTML into drawer; server returns entire page, so extract body content
      const $tmp = $('<div>').html(html);
      const content = $tmp.find('#cart-content, .cart').html() || $tmp.find('main').html();
      $('#cart-content').html(content);
      // attach quantity controls handlers for items loaded inside drawer
      $('#cart-content').find('.qty-decrease, .qty-increase').on('click', function(e){
        e.preventDefault();
        const $row = $(this).closest('.cart-item');
        const id = $row.data('id');
        const $input = $row.find('.qty-input');
        let qty = parseInt($input.val()||1,10);
        if($(this).hasClass('qty-decrease')) qty = Math.max(1, qty - 1); else qty = qty + 1;
        $.post(`/cart/update/${id}/`, {quantity: qty}, function(resp){
          if(resp.success){
            $input.val(qty);
            // update subtotal/total if provided
            if(resp.item_total_html) $row.find('.item-total').html(resp.item_total_html);
            if(resp.cart_total_html) $('#cart-total').html(resp.cart_total_html);
            $('.cart-count').text(resp.cart_count || $('.cart-count').text());
          }
        });
      });
    });
  });

  $('#cart-backdrop, #close-cart').on('click', function(){
    $('#cart-drawer').removeClass('show');
    $('#cart-drawer').hide();
    $('#open-cart').attr('aria-expanded','false');
  });

  // AJAX Product Search & Filtering
  $('#search-btn').on('click', function(e){
    e.preventDefault();
    performSearch();
  });

  // Also search on Enter in search input
  $('#search-q').on('keypress', function(e){
    if(e.which === 13) {
      e.preventDefault();
      performSearch();
    }
  });

  function performSearch(){
    const q = $('#search-q').val().trim();
    const priceMin = $('#price-min').val();
    const priceMax = $('#price-max').val();
    const category = $('.cat-btn.active').data('category') || 'all';

    const params = new URLSearchParams();
    if(q) params.append('q', q);
    if(category && category !== 'all') params.append('category', category);
    if(priceMin) params.append('price_min', priceMin);
    if(priceMax) params.append('price_max', priceMax);

    $.ajax({
      url: '/api/search/',
      data: params.toString(),
      method: 'GET',
      dataType: 'json',
      success: function(data){
        renderSearchResults(data.results);
      },
      error: function(){
        toast('Search failed', 'error');
      }
    });
  }

  function renderSearchResults(products){
    const grid = $('#product-grid');
    grid.empty();

    if(products.length === 0){
      grid.html('<p style="grid-column:1/-1;text-align:center;">No products found.</p>');
      return;
    }

    products.forEach(function(p){
      const card = `
        <article class="product-card skeleton-card" data-category="${p.category.slug}" role="article">
          <a href="/products/${p.slug}/" aria-label="View ${p.name}">
            <div class="skeleton-img">
              <img class="lazy" data-src="${p.image || '/static/images/placeholder.png'}" src="/static/images/placeholder.png" alt="${p.name}">
            </div>
            <h3 class="title">${p.name}</h3>
          </a>
          <div class="meta">
            <p class="price">$${parseFloat(p.price).toFixed(2)}</p>
          </div>
        </article>
      `;
      grid.append(card);
    });

    // Re-init lazy loading for new images
    initLazy();
    $('#pagination').text(`${products.length} result${products.length === 1 ? '' : 's'}`);
  }

  // Update active category button when clicked
  $('.cat-btn').on('click', function(){
    $('.cat-btn').removeClass('active');
    $(this).addClass('active');
    const cat = $(this).data('category');
    if(cat === 'all'){
      $('#product-grid .product-card').show();
    } else {
      $('#product-grid .product-card').each(function(){
        const c = $(this).data('category');
        if(c === cat) $(this).show(); else $(this).hide();
      });
    }
  });
});


