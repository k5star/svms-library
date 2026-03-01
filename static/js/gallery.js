function galleryApp() {
    return {
        filters: {
            media_type: '',
            capture_type: '',
            channel: '',
            direction: '',
            date_from: '',
            date_to: '',
            starred: false,
            tag: '',
        },
        lightbox: {
            open: false,
            type: 'image',
            src: '',
        },

        applyFilters() {
            const params = new URLSearchParams();
            params.set('page', '1');

            if (this.filters.media_type) params.set('media_type', this.filters.media_type);
            if (this.filters.capture_type) params.set('capture_type', this.filters.capture_type);
            if (this.filters.channel) params.set('channel', this.filters.channel);
            if (this.filters.direction) params.set('direction', this.filters.direction);
            if (this.filters.date_from) params.set('date_from', this.filters.date_from);
            if (this.filters.date_to) params.set('date_to', this.filters.date_to);
            if (this.filters.starred) params.set('starred', 'true');
            if (this.filters.tag) params.set('tag', this.filters.tag);

            const grid = document.getElementById('media-grid');
            grid.setAttribute('hx-get', '/gallery/grid?' + params.toString());
            htmx.trigger(grid, 'load');
            htmx.process(grid);
            htmx.ajax('GET', '/gallery/grid?' + params.toString(), { target: '#media-grid', swap: 'innerHTML' });
        },

        resetFilters() {
            this.filters = {
                media_type: '',
                capture_type: '',
                channel: '',
                direction: '',
                date_from: '',
                date_to: '',
                starred: false,
                tag: '',
            };
            this.applyFilters();
        },

        openLightbox(type, src) {
            this.lightbox.type = type;
            this.lightbox.src = src;
            this.lightbox.open = true;
        },

        closeLightbox() {
            this.lightbox.open = false;
            this.lightbox.src = '';
        },
    };
}
