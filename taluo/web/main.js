async function fetchJSON(url) {
	const res = await fetch(url);
	if (!res.ok) throw new Error(`加载失败: ${url}`);
	return res.json();
}

function pickRandom(array) {
	return array[Math.floor(Math.random() * array.length)];
}

function randomBool() {
	return Math.random() < 0.5;
}

async function loadAll() {
	const [cards, imageIndex] = await Promise.all([
		fetchJSON('../data/cards_en.json'),
		fetchJSON('../images/index.json')
	]);
	return { cards, imageIndex };
}

function findCardByName(cards, englishName) {
	return cards.find(c => (c.name && c.name.trim().toLowerCase()) === englishName.trim().toLowerCase());
}

function normalizeTitle(card, isReversed) {
	const cn = card.cn || '';
	const en = card.name || '';
	const ori = isReversed ? '逆位' : '正位';
	if (cn) return `${cn} (${en})`;
	return en || 'Unknown';
}

function render(card, isReversed, imageIndex) {
	const titleEl = document.getElementById('cardTitle');
	const oriEl = document.getElementById('orientation');
	const imgEl = document.getElementById('cardImg');
	const descEl = document.getElementById('descText');

	const title = normalizeTitle(card, isReversed);
	titleEl.textContent = title;
	oriEl.textContent = isReversed ? '逆位' : '正位';
	imgEl.style.transform = isReversed ? 'rotate(180deg)' : 'none';

	const imgFile = imageIndex[card.name] || imageIndex[card.altName || ''] || '';
	if (imgFile) {
		imgEl.src = `../images/${imgFile}`;
		imgEl.alt = card.name;
	} else {
		imgEl.removeAttribute('src');
		imgEl.alt = 'no-image';
	}

	const upright = card.meanings && (card.meanings.light || card.meanings.upright);
	const reversed = card.meanings && (card.meanings.shadow || card.meanings.reversed);
	const text = isReversed ? (Array.isArray(reversed) ? reversed.join('；') : (reversed || '')) : (Array.isArray(upright) ? upright.join('；') : (upright || ''));

	descEl.textContent = text || '暂无牌义。';
}

async function main() {
	const { cards, imageIndex } = await loadAll();
	const btn = document.getElementById('drawBtn');
	const qEl = document.getElementById('question');
	btn.addEventListener('click', () => {
		const orientationReversed = randomBool();
		const card = pickRandom(cards);
		render(card, orientationReversed, imageIndex);
		if (qEl && qEl.value) {
			const t = document.getElementById('cardTitle');
			if (t) t.textContent = `${t.textContent} ｜ 针对：“${qEl.value}”`;
		}
	});
}

main().catch(err => {
	console.error(err);
	alert('初始化失败，请先运行下载脚本并启动本地服务器。');
});


